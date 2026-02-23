from __future__ import annotations

from typing import Any, Dict
from pathlib import Path


def export_minutes_to_docx(minutes: Dict[str, Any], out_path: str | Path) -> Path:
    """Create a DOCX file from minutes JSON."""
    try:
        from docx import Document  # type: ignore
    except Exception as e:  # pragma: no cover
        raise RuntimeError(
            "python-docx is required. Install dependencies: pip install -r requirements.txt"
        ) from e

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    doc = Document()
    title = minutes.get("meeting_title", "Meeting Minutes")
    mdate = minutes.get("meeting_date", "TBD")
    attendees = minutes.get("attendees", [])

    doc.add_heading(f"Meeting Minutes: {title}", level=1)
    doc.add_paragraph(f"Date: {mdate}")
    if attendees:
        doc.add_paragraph(f"Attendees: {', '.join(attendees)}")

    def add_bullets(heading: str, items: list[str]):
        doc.add_heading(heading, level=2)
        if items:
            for i in items:
                doc.add_paragraph(i, style="List Bullet")
        else:
            doc.add_paragraph("(None recorded)")

    add_bullets("Summary", minutes.get("summary", []))
    add_bullets("Decisions", minutes.get("decisions", []))

    doc.add_heading("Action Items", level=2)
    action_items = minutes.get("action_items", [])
    if action_items:
        table = doc.add_table(rows=1, cols=3)
        hdr = table.rows[0].cells
        hdr[0].text = "Owner"
        hdr[1].text = "Task"
        hdr[2].text = "Due"
        for a in action_items:
            row = table.add_row().cells
            row[0].text = str(a.get("owner", "TBD"))
            row[1].text = str(a.get("task", "TBD"))
            row[2].text = str(a.get("due_date", "TBD"))
    else:
        doc.add_paragraph("(None recorded)")

    add_bullets("Risks / Blockers", minutes.get("risks_or_blockers", []))
    add_bullets("Next Steps", minutes.get("next_steps", []))

    doc.save(out_path)
    return out_path
