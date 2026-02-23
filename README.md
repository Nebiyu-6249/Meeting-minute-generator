# Meeting Minutes Generator (Speech-to-Text + ChatGPT)

A deployable **Meeting Minutes Generator** that:
1) accepts an **audio recording** *(wav/mp3/m4a)* or a **raw transcript**,  
2) runs **speech-to-text** (OpenAI transcription),  
3) generates well-structured **meeting minutes** using the **ChatGPT API**,  
4) lets you **download a .docx** file.

> ✅ No Jupyter notebooks.  
> ✅ FastAPI backend + simple web UI.  
> ✅ Uses **OpenAI only** (no other frontier model APIs).

---

## Features

- Upload audio → transcribe → minutes
- Paste transcript → minutes
- Structured output (Summary, Decisions, Action Items, Notes)
- Export to **DOCX**
- JSON API endpoints for easy integration

---

## Quickstart (Local)

### 1) Create env + install deps
```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2) Configure environment
```bash
cp .env.example .env
# edit .env and set OPENAI_API_KEY
```

### 3) Run
```bash
uvicorn app.main:app --reload --port 8000
```

Open:
- Web UI: http://localhost:8000
- Health: http://localhost:8000/healthz

---

## Docker

```bash
docker build -t meeting-minutes-generator .
docker run --rm -p 8000:8000 --env-file .env meeting-minutes-generator
```

---

## API

### POST `/api/minutes/text`
JSON body:
```json
{
  "transcript": "....",
  "meeting_title": "Weekly Standup",
  "meeting_date": "2026-02-23",
  "attendees": ["Aisha", "Omar"]
}
```

### POST `/api/minutes/audio`
Multipart form fields:
- `file`: audio file
- `meeting_title` (optional)
- `meeting_date` (optional)
- `attendees` (optional comma-separated)

Returns JSON with:
- transcript
- minutes_json
- minutes_markdown

---

## Notes

- Configure models via env:
  - `OPENAI_CHAT_MODEL` (default: `gpt-4o-mini`)
  - `OPENAI_TRANSCRIBE_MODEL` (default: `whisper-1`)

If your OpenAI account requires a different model name, just override the env var.

---

## Project layout

```
app/
  main.py
  config.py
  schemas.py
  services/
    openai_service.py
    minutes_service.py
  utils/
    docx_export.py
templates/
  index.html
  result.html
sample_data/
  sample_meeting_transcript.docx
```
