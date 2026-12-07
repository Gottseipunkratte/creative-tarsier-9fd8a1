from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.entities import AiProvider
from app.models.enums import ProviderType
from app.providers.base import ProviderError
from app.providers.factory import build_provider, list_provider_types
from app.schemas.dtos import ProviderCreate, ProviderOut, ProviderTestResult, ProviderUpdate
from app.security.crypto import decrypt_secret, encrypt_secret
from app.services.logging import log_action

router = APIRouter()


def _to_out(provider: AiProvider) -> ProviderOut:
    return ProviderOut(
        id=provider.id,
        name=provider.name,
        provider_type=provider.provider_type,
        base_url=provider.base_url,
        is_enabled=provider.is_enabled,
        has_api_key=bool(provider.api_key_encrypted),
        settings=provider.settings or {},
        created_at=provider.created_at,
        updated_at=provider.updated_at,
    )


@router.get("/types")
def provider_types() -> list[dict[str, str]]:
    return list_provider_types()


@router.get("", response_model=list[ProviderOut])
def list_providers(db: Session = Depends(get_db)) -> list[ProviderOut]:
    rows = db.scalars(select(AiProvider).order_by(AiProvider.name)).all()
    return [_to_out(row) for row in rows]


@router.post("", response_model=ProviderOut, status_code=201)
def create_provider(payload: ProviderCreate, db: Session = Depends(get_db)) -> ProviderOut:
    if payload.provider_type not in {t.value for t in ProviderType}:
        raise HTTPException(status_code=400, detail="Unbekannter Provider-Typ")
    existing = db.scalar(select(AiProvider).where(AiProvider.name == payload.name))
    if existing:
        raise HTTPException(status_code=409, detail="Provider-Name bereits vergeben")
    provider = AiProvider(
        name=payload.name,
        provider_type=payload.provider_type,
        base_url=payload.base_url,
        api_key_encrypted=encrypt_secret(payload.api_key) if payload.api_key else None,
        is_enabled=payload.is_enabled,
        settings=payload.settings or {},
    )
    db.add(provider)
    db.commit()
    db.refresh(provider)
    log_action(
        db,
        action="provider.created",
        details={"id": provider.id, "type": provider.provider_type, "name": provider.name},
    )
    return _to_out(provider)


@router.get("/{provider_id}", response_model=ProviderOut)
def get_provider(provider_id: int, db: Session = Depends(get_db)) -> ProviderOut:
    provider = db.get(AiProvider, provider_id)
    if not provider:
        raise HTTPException(status_code=404, detail="Provider nicht gefunden")
    return _to_out(provider)


@router.patch("/{provider_id}", response_model=ProviderOut)
def update_provider(
    provider_id: int, payload: ProviderUpdate, db: Session = Depends(get_db)
) -> ProviderOut:
    provider = db.get(AiProvider, provider_id)
    if not provider:
        raise HTTPException(status_code=404, detail="Provider nicht gefunden")
    data = payload.model_dump(exclude_unset=True, exclude={"api_key", "clear_api_key"})
    for key, value in data.items():
        setattr(provider, key, value)
    if payload.clear_api_key:
        provider.api_key_encrypted = None
    elif payload.api_key is not None:
        provider.api_key_encrypted = encrypt_secret(payload.api_key) if payload.api_key else None
    db.commit()
    db.refresh(provider)
    log_action(db, action="provider.updated", details={"id": provider.id})
    return _to_out(provider)


@router.delete("/{provider_id}", status_code=204)
def delete_provider(provider_id: int, db: Session = Depends(get_db)) -> None:
    provider = db.get(AiProvider, provider_id)
    if not provider:
        raise HTTPException(status_code=404, detail="Provider nicht gefunden")
    db.delete(provider)
    db.commit()
    log_action(db, action="provider.deleted", details={"id": provider_id})


@router.post("/{provider_id}/test", response_model=ProviderTestResult)
async def test_provider(provider_id: int, db: Session = Depends(get_db)) -> ProviderTestResult:
    provider = db.get(AiProvider, provider_id)
    if not provider:
        raise HTTPException(status_code=404, detail="Provider nicht gefunden")
    api_key = decrypt_secret(provider.api_key_encrypted) if provider.api_key_encrypted else None
    try:
        impl = build_provider(
            provider.provider_type,
            api_key=api_key,
            base_url=provider.base_url,
            settings=provider.settings or {},
        )
        models = await impl.list_models()
        return ProviderTestResult(ok=True, message="Verbindung erfolgreich", models=models)
    except ProviderError as exc:
        return ProviderTestResult(ok=False, message=f"{exc.code}: {exc.message}", models=[])
    except Exception as exc:  # noqa: BLE001
        return ProviderTestResult(ok=False, message=str(exc), models=[])