# Meeting Minutes Generator (FastAPI + OpenAI Transcription + Chat Completions)

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.11%2B-blue" />
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-Framework-success" />
  <img alt="OpenAI" src="https://img.shields.io/badge/OpenAI-SDK-lightgrey" />
  <img alt="Docker" src="https://img.shields.io/badge/Docker-ready-informational" />
</p>

<p align="center">
  <b>Quick links:</b>
  <a href="#quickstart-local">Quickstart</a> •
  <a href="#run-with-docker">Docker</a> •
  <a href="#api">API</a> •
  <a href="#minutes-json-schema">JSON schema</a>
</p>

<!-- Formatting enhancements only; original wording preserved. -->

> Generate clean, structured **meeting minutes** from either:
>
> - an **audio recording** (`.wav`, `.mp3`, `.m4a`, etc.), or
> - a **pasted transcript**
>
> The app can output minutes as **Markdown (previewable in the UI)** and optionally export a **.docx** you can download.
>
---

## Table of contents

- [What it does](#what-it-does)
- [Features](#features)
- [Tech stack](#tech-stack)
- [Quickstart (local)](#quickstart-local)
- [Run with Docker](#run-with-docker)
- [Configuration](#configuration)
- [Usage](#usage)
  - [Web UI](#web-ui)
  - [API](#api)
- [Minutes JSON schema](#minutes-json-schema)
- [Project layout](#project-layout)
- [Notes on privacy & safety](#notes-on-privacy--safety)
- [Troubleshooting](#troubleshooting)
- [License](#license)

---

## What it does

1. **(Optional) Transcribe audio** using OpenAI’s transcription endpoint (default model: `whisper-1`)
2. Convert transcript → **structured minutes** using an OpenAI chat model (default: `gpt-4o-mini`)
3. Render minutes as:
   - **Markdown** (and HTML preview in the UI)
   - **DOCX** (downloadable)

---

## Features

- Upload audio → transcribe → minutes
- Paste transcript → minutes (skips transcription)
- Output structure includes:
  - Summary
  - Decisions
  - Action Items (table)
  - Risks / Blockers
  - Next Steps
- Downloadable **DOCX** export
- JSON API endpoints for integration

---

## Tech stack

- **FastAPI** (backend + API)
- **Jinja2** templates (simple UI)
- **OpenAI Python SDK v1** (`openai>=1,<2`)
- **python-docx** for DOCX export
- **markdown** library for Markdown → HTML preview
- Tailwind CSS via CDN in the templates (for quick styling)

---

## Quickstart (local)

### Requirements

- Python **3.11+** recommended

### Install

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Configure env

```bash
cp .env.example .env
# edit .env and set OPENAI_API_KEY
```

### Run

```bash
uvicorn app.main:app --reload --port 8000
```

Open:

- Web UI: http://localhost:8000
- Health check: http://localhost:8000/healthz

---

## Run with Docker

```bash
docker build -t meeting-minutes-generator .
docker run --rm -p 8000:8000 --env-file .env meeting-minutes-generator
```

---

## Configuration

Configuration comes from `.env` and/or environment variables.

| Variable | Default | Purpose |
|---|---:|---|
| `OPENAI_API_KEY` | **required** | OpenAI API key |
| `OPENAI_CHAT_MODEL` | `gpt-4o-mini` | Chat model used to generate minutes JSON |
| `OPENAI_TRANSCRIBE_MODEL` | `whisper-1` | Model used to transcribe uploaded audio |
| `APP_ENV` | `dev` | App environment label (currently informational) |
| `MAX_AUDIO_MB` | `50` | Max audio upload size (MB) |

> Note: `MAX_AUDIO_MB` corresponds to `settings.max_audio_mb` (default `50`).  
> If you want this to be configurable via env without code changes, add a matching field/env mapping or set `max_audio_mb` via pydantic’s field naming rules.

---

## Usage

### Web UI

Go to http://localhost:8000 and choose one:

**Option A: Upload audio**
- Select a file (UI accepts `.wav,.mp3,.m4a,.mp4,.mpeg,.webm`)
- (Optional) meeting title, date, attendees
- Choose output format:
  - **Markdown** (preview)
  - **DOCX** (download)

**Option B: Paste transcript**
- Paste transcript text
- Provide optional metadata (title/date/attendees)
- Choose output format

If DOCX is selected, the results page includes a download link served from:

- `GET /download/{filename}`

### API

#### `POST /api/minutes/text`

Generate minutes from a transcript.

Request body:

```json
{
  "transcript": "....",
  "meeting_title": "Weekly Standup",
  "meeting_date": "2026-02-23",
  "attendees": ["Aisha", "Omar"]
}
```

Example:

```bash
curl -s http://localhost:8000/api/minutes/text   -H "Content-Type: application/json"   -d '{"transcript":"...","meeting_title":"Weekly Standup","meeting_date":"2026-02-23","attendees":["Aisha","Omar"]}'
```

Response:

```json
{
  "transcript": "...",
  "minutes_json": { "...": "..." },
  "minutes_markdown": "..."
}
```

#### `POST /api/minutes/audio`

Upload audio, transcribe it, then generate minutes.

Multipart fields:
- `file` (**required**): audio file
- `meeting_title` (optional)
- `meeting_date` (optional)
- `attendees` (optional): comma-separated string (e.g. `"Aisha, Omar"`)

Example:

```bash
curl -s http://localhost:8000/api/minutes/audio   -F "file=@/path/to/meeting.m4a"   -F "meeting_title=Weekly Standup"   -F "meeting_date=2026-02-23"   -F "attendees=Aisha, Omar"
```

Response shape is the same as `/api/minutes/text`.

---

## Minutes JSON schema

The chat model is instructed to return **one JSON object** with exactly these keys:

```json
{
  "meeting_title": "string",
  "meeting_date": "string (YYYY-MM-DD preferred)",
  "attendees": ["string"],
  "summary": ["string"],
  "decisions": ["string"],
  "action_items": [
    { "owner": "string", "task": "string", "due_date": "string" }
  ],
  "risks_or_blockers": ["string"],
  "next_steps": ["string"]
}
```

Rules enforced by the prompt:
- Be concise but specific
- Unknown fields should be `"TBD"` (not `null`)
- Do **not** add extra keys

---

## Project layout

```
app/
  main.py                  # FastAPI routes (UI + API)
  config.py                # settings + env handling
  schemas.py               # Pydantic models
  services/
    openai_service.py      # OpenAI SDK wrapper (transcription + JSON chat)
    minutes_service.py     # prompt + minutes_json + markdown formatting
  utils/
    docx_export.py         # DOCX export via python-docx
templates/
  index.html               # upload/paste UI
  result.html              # output view + optional download link
sample_data/
  sample_meeting_transcript.docx
```

---

## Notes on privacy & safety

- **Transcripts and audio are sent to OpenAI** for transcription and summarization. Don’t use this app for sensitive content unless that’s acceptable for your organization.
- Uploaded audio is written to a temporary file under `tmp_outputs/` and deleted after transcription.
- Generated DOCX files are saved under `tmp_outputs/` and served via `/download/{filename}`. If you deploy this publicly, consider adding:
  - authentication,
  - automatic cleanup of old files,
  - rate limiting, and
  - tighter validation on download paths.

---

## Troubleshooting

- **`OPENAI_API_KEY is not set`**
  - Create `.env` from `.env.example` and set `OPENAI_API_KEY`, or export it in your shell.

- **`openai package is required`**
  - Install dependencies: `pip install -r requirements.txt`

- **Transcription fails / unsupported audio**
  - Try another format (`.mp3` / `.wav`) and confirm the file is under the size limit (default: 50MB).

- **Minutes JSON is missing keys / invalid**
  - The app asks for JSON output, but LLMs can still fail occasionally. If this happens, try:
    - a more capable chat model via `OPENAI_CHAT_MODEL`, or
    - reducing transcript length (paste a shorter transcript).

---


