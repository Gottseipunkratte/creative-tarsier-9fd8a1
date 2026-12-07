from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from app.presets.rtx_2080_ti import RTX_2080_TI_PRESETS

router = APIRouter()


@router.get("/rtx-2080-ti")
def rtx_2080_ti_presets() -> dict[str, Any]:
    return RTX_2080_TI_PRESETS


@router.get("")
def list_presets() -> dict[str, Any]:
    return {
        "available": ["rtx-2080-ti"],
        "default": "rtx-2080-ti",
        "shared_model_policy": "Ein geteiltes Modell im VRAM; Mitarbeiter über Systemprompts trennen",
    }
