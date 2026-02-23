from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.schemas import MinutesRequest, MinutesResponse
from app.services.openai_service import OpenAIService
from app.services.minutes_service import minutes_json, minutes_markdown
from app.utils.docx_export import export_minutes_to_docx

# Load .env early (works in local dev; Docker can pass env vars directly)
load_dotenv(override=False)

BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = BASE_DIR / "templates"
OUTPUT_DIR = BASE_DIR / "tmp_outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

app = FastAPI(title="Meeting Minutes Generator", version="1.0.0")

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/generate", response_class=HTMLResponse)
async def generate_minutes_ui(
    request: Request,
    transcript_text: Optional[str] = Form(default=None),
    meeting_title: Optional[str] = Form(default=None),
    meeting_date: Optional[str] = Form(default=None),
    attendees: Optional[str] = Form(default=None),  # comma-separated
    output_format: str = Form(default="markdown"),
    file: Optional[UploadFile] = File(default=None),
):
    # Parse attendees
    attendees_list: Optional[List[str]] = None
    if attendees:
        attendees_list = [a.strip() for a in attendees.split(",") if a.strip()]

    # Obtain transcript
    transcript: str = (transcript_text or "").strip()
    if file is not None and file.filename:
        # Basic size check (UploadFile doesn't always expose size; read to disk safely)
        suffix = Path(file.filename).suffix.lower()
        tmp_audio = OUTPUT_DIR / f"{uuid4().hex}{suffix}"
        content = await file.read()
        max_bytes = settings.max_audio_mb * 1024 * 1024
        if len(content) > max_bytes:
            return templates.TemplateResponse(
                "result.html",
                {
                    "request": request,
                    "error": f"Audio file too large. Max is {settings.max_audio_mb}MB.",
                },
                status_code=413,
            )
        tmp_audio.write_bytes(content)

        try:
            oai = OpenAIService()
            transcript = oai.transcribe_audio(str(tmp_audio))
        except Exception as e:
            return templates.TemplateResponse(
                "result.html",
                {"request": request, "error": str(e)},
                status_code=500,
            )
        finally:
            # Keep temp audio? We'll remove to keep disk clean.
            try:
                tmp_audio.unlink(missing_ok=True)
            except Exception:
                pass

    if not transcript:
        return templates.TemplateResponse(
            "result.html",
            {"request": request, "error": "Please upload an audio file OR paste a transcript."},
            status_code=400,
        )

    # Generate minutes (JSON + markdown)
    try:
        mins = minutes_json(
            transcript=transcript,
            meeting_title=meeting_title,
            meeting_date=meeting_date,
            attendees=attendees_list,
        )
        md = minutes_markdown(mins)
    except Exception as e:
        return templates.TemplateResponse(
            "result.html",
            {"request": request, "error": str(e)},
            status_code=500,
        )

    # Optional DOCX export
    download_url = None
    if output_format == "docx":
        out_id = uuid4().hex
        out_path = OUTPUT_DIR / f"minutes_{out_id}.docx"
        try:
            export_minutes_to_docx(mins, out_path)
            download_url = f"/download/{out_path.name}"
        except Exception as e:
            return templates.TemplateResponse(
                "result.html",
                {"request": request, "error": f"DOCX export failed: {e}"},
                status_code=500,
            )

    # Render result
    try:
        import markdown as mdlib  # type: ignore
        minutes_html = mdlib.markdown(md, extensions=["tables"])
    except Exception:
        minutes_html = "<pre>" + md.replace("<", "&lt;").replace(">", "&gt;") + "</pre>"

    return templates.TemplateResponse(
        "result.html",
        {
            "request": request,
            "transcript": transcript,
            "minutes_markdown": md,
            "minutes_html": minutes_html,
            "download_url": download_url,
        },
    )


@app.get("/download/{filename}")
def download_file(filename: str):
    path = OUTPUT_DIR / filename
    if not path.exists():
        return JSONResponse({"detail": "Not found"}, status_code=404)
    return FileResponse(
        path,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=filename,
    )


# -----------------------------
# JSON API
# -----------------------------

@app.post("/api/minutes/text", response_model=MinutesResponse)
def api_minutes_text(payload: MinutesRequest):
    mins = minutes_json(
        transcript=payload.transcript,
        meeting_title=payload.meeting_title,
        meeting_date=payload.meeting_date,
        attendees=payload.attendees,
    )
    md = minutes_markdown(mins)
    return MinutesResponse(transcript=payload.transcript, minutes_json=mins, minutes_markdown=md)


@app.post("/api/minutes/audio", response_model=MinutesResponse)
async def api_minutes_audio(
    file: UploadFile = File(...),
    meeting_title: Optional[str] = Form(default=None),
    meeting_date: Optional[str] = Form(default=None),
    attendees: Optional[str] = Form(default=None),
):
    attendees_list: Optional[List[str]] = None
    if attendees:
        attendees_list = [a.strip() for a in attendees.split(",") if a.strip()]

    suffix = Path(file.filename).suffix.lower()
    tmp_audio = OUTPUT_DIR / f"{uuid4().hex}{suffix}"
    content = await file.read()
    max_bytes = settings.max_audio_mb * 1024 * 1024
    if len(content) > max_bytes:
        return JSONResponse({"detail": f"Audio file too large. Max is {settings.max_audio_mb}MB."}, status_code=413)
    tmp_audio.write_bytes(content)

    oai = OpenAIService()
    try:
        transcript = oai.transcribe_audio(str(tmp_audio))
    finally:
        try:
            tmp_audio.unlink(missing_ok=True)
        except Exception:
            pass

    mins = minutes_json(transcript, meeting_title, meeting_date, attendees_list)
    md = minutes_markdown(mins)
    return MinutesResponse(transcript=transcript, minutes_json=mins, minutes_markdown=md)
