from __future__ import annotations

from pathlib import Path
from typing import Any

from app.sandbox.executor import SandboxError, resolve_safe_path
from app.tools.base import ToolContext, ToolResult


def _target(ctx: ToolContext, relative: str) -> Path:
    path = resolve_safe_path(ctx.employee.id, relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def docs_pdf(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    relative = args.get("path") or "dokumente/bericht.pdf"
    title = args.get("title") or "Bericht"
    paragraphs = args.get("paragraphs") or [args.get("content") or ""]
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
    except ImportError as exc:
        return ToolResult(ok=False, error=f"reportlab fehlt: {exc}")

    try:
        path = _target(ctx, relative)
    except SandboxError as exc:
        return ToolResult(ok=False, error=f"{exc.code}: {exc.message}")

    c = canvas.Canvas(str(path), pagesize=A4)
    width, height = A4
    y = height - 72
    c.setFont("Helvetica-Bold", 16)
    c.drawString(72, y, str(title)[:120])
    y -= 28
    c.setFont("Helvetica", 11)
    for para in paragraphs:
        for line in str(para).splitlines() or [""]:
            if y < 72:
                c.showPage()
                c.setFont("Helvetica", 11)
                y = height - 72
            c.drawString(72, y, line[:110])
            y -= 14
    c.save()
    return ToolResult(ok=True, data={"path": relative, "bytes": path.stat().st_size, "format": "pdf"})


def docs_docx(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    relative = args.get("path") or "dokumente/bericht.docx"
    title = args.get("title") or "Bericht"
    paragraphs = args.get("paragraphs") or [args.get("content") or ""]
    try:
        from docx import Document
    except ImportError as exc:
        return ToolResult(ok=False, error=f"python-docx fehlt: {exc}")
    try:
        path = _target(ctx, relative)
    except SandboxError as exc:
        return ToolResult(ok=False, error=f"{exc.code}: {exc.message}")

    doc = Document()
    doc.add_heading(str(title), level=1)
    for para in paragraphs:
        doc.add_paragraph(str(para))
    doc.save(str(path))
    return ToolResult(ok=True, data={"path": relative, "bytes": path.stat().st_size, "format": "docx"})


def docs_xlsx(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    relative = args.get("path") or "dokumente/tabelle.xlsx"
    sheet_name = args.get("sheet") or "Daten"
    rows = args.get("rows") or [["Spalte A", "Spalte B"], ["1", "2"]]
    try:
        from openpyxl import Workbook
    except ImportError as exc:
        return ToolResult(ok=False, error=f"openpyxl fehlt: {exc}")
    try:
        path = _target(ctx, relative)
    except SandboxError as exc:
        return ToolResult(ok=False, error=f"{exc.code}: {exc.message}")

    wb = Workbook()
    ws = wb.active
    ws.title = str(sheet_name)[:31]
    for row in rows:
        ws.append(list(row))
    wb.save(str(path))
    return ToolResult(ok=True, data={"path": relative, "bytes": path.stat().st_size, "format": "xlsx"})


def docs_pptx(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    relative = args.get("path") or "dokumente/praesentation.pptx"
    title = args.get("title") or "Präsentation"
    slides = args.get("slides") or [{"title": title, "bullets": [args.get("content") or "Inhalt"]}]
    try:
        from pptx import Presentation
        from pptx.util import Inches, Pt
    except ImportError as exc:
        return ToolResult(ok=False, error=f"python-pptx fehlt: {exc}")
    try:
        path = _target(ctx, relative)
    except SandboxError as exc:
        return ToolResult(ok=False, error=f"{exc.code}: {exc.message}")

    prs = Presentation()
    for slide_data in slides:
        layout = prs.slide_layouts[1]
        slide = prs.slides.add_slide(layout)
        slide.shapes.title.text = str(slide_data.get("title") or title)
        body = slide.shapes.placeholders[1].text_frame
        body.clear()
        bullets = slide_data.get("bullets") or []
        for i, bullet in enumerate(bullets):
            if i == 0:
                body.text = str(bullet)
            else:
                p = body.add_paragraph()
                p.text = str(bullet)
                p.level = 0
    prs.save(str(path))
    return ToolResult(ok=True, data={"path": relative, "bytes": path.stat().st_size, "format": "pptx"})