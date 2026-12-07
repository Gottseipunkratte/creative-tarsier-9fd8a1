from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.phase4 import KnowledgeEntry, KnowledgeLink
from app.services.logging import log_action
from app.websocket.hub import hub


FTS_DDL = """
CREATE VIRTUAL TABLE IF NOT EXISTS knowledge_fts USING fts5(
  title, body, category, tags,
  content='knowledge_entries',
  content_rowid='id',
  tokenize='unicode61'
);
"""

FTS_TRIGGERS = """
CREATE TRIGGER IF NOT EXISTS knowledge_ai AFTER INSERT ON knowledge_entries BEGIN
  INSERT INTO knowledge_fts(rowid, title, body, category, tags)
  VALUES (new.id, new.title, new.body, new.category, new.tags);
END;
CREATE TRIGGER IF NOT EXISTS knowledge_ad AFTER DELETE ON knowledge_entries BEGIN
  INSERT INTO knowledge_fts(knowledge_fts, rowid, title, body, category, tags)
  VALUES('delete', old.id, old.title, old.body, old.category, old.tags);
END;
CREATE TRIGGER IF NOT EXISTS knowledge_au AFTER UPDATE ON knowledge_entries BEGIN
  INSERT INTO knowledge_fts(knowledge_fts, rowid, title, body, category, tags)
  VALUES('delete', old.id, old.title, old.body, old.category, old.tags);
  INSERT INTO knowledge_fts(rowid, title, body, category, tags)
  VALUES (new.id, new.title, new.body, new.category, new.tags);
END;
"""


def ensure_fts(db: Session) -> None:
    db.execute(text(FTS_DDL))
    for stmt in FTS_TRIGGERS.strip().split("END;"):
        s = stmt.strip()
        if s:
            db.execute(text(s + "END;"))
    db.commit()


class SecondBrainService:
    def __init__(self, db: Session) -> None:
        self.db = db
        ensure_fts(db)

    def create(
        self,
        *,
        title: str,
        body: str,
        category: str = "allgemein",
        tags: list[str] | None = None,
        source_type: str = "manual",
        source_ref: str | None = None,
        employee_id: int | None = None,
        is_personal: bool = False,
    ) -> KnowledgeEntry:
        entry = KnowledgeEntry(
            title=title,
            body=body,
            category=category,
            tags=tags or [],
            source_type=source_type,
            source_ref=source_ref,
            employee_id=employee_id,
            is_personal=is_personal,
        )
        self.db.add(entry)
        self.db.commit()
        self.db.refresh(entry)
        log_action(
            self.db,
            action="brain.created",
            details={"id": entry.id, "category": category, "source_type": source_type},
        )
        hub.broadcast_sync({"type": "brain.updated", "payload": {"id": entry.id}})
        return entry

    def link(self, from_id: int, to_id: int, relation: str = "related") -> KnowledgeLink:
        link = KnowledgeLink(from_entry_id=from_id, to_entry_id=to_id, relation=relation)
        self.db.add(link)
        self.db.commit()
        self.db.refresh(link)
        return link

    def search(
        self,
        query: str,
        *,
        category: str | None = None,
        employee_id: int | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        if not query.strip():
            return []
        # FTS5 query – funktioniert ohne KI
        sql = """
        SELECT e.id, e.title, e.body, e.category, e.tags, e.source_type, e.employee_id, e.is_personal,
               bm25(knowledge_fts) AS rank
        FROM knowledge_fts
        JOIN knowledge_entries e ON e.id = knowledge_fts.rowid
        WHERE knowledge_fts MATCH :q
        """
        params: dict[str, Any] = {"q": query, "limit": limit}
        if category:
            sql += " AND e.category = :category"
            params["category"] = category
        if employee_id is not None:
            sql += " AND (e.employee_id = :employee_id OR e.is_personal = 0)"
            params["employee_id"] = employee_id
        sql += " ORDER BY rank LIMIT :limit"
        rows = self.db.execute(text(sql), params).mappings().all()
        return [dict(r) for r in rows]

    def list_entries(self, limit: int = 100) -> list[KnowledgeEntry]:
        from sqlalchemy import select

        return list(
            self.db.scalars(select(KnowledgeEntry).order_by(KnowledgeEntry.id.desc()).limit(limit)).all()
        )

    def capture(
        self,
        *,
        title: str,
        body: str,
        category: str,
        source_type: str,
        source_ref: str | None = None,
        tags: list[str] | None = None,
        employee_id: int | None = None,
    ) -> KnowledgeEntry:
        return self.create(
            title=title,
            body=body,
            category=category,
            tags=tags or [source_type],
            source_type=source_type,
            source_ref=source_ref,
            employee_id=employee_id,
            is_personal=employee_id is not None and category == "personal",
        )