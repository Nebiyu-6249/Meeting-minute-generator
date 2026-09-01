# meeting-minute-generator

**Turn a meeting audio file or pasted transcript into structured minutes: summary, decisions, action items, risks, next steps. Ships as a FastAPI web UI and JSON API.**

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-Whisper%20%2B%20GPT-412991?logo=openai&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)

## The problem

Meeting notes are useful if they capture the four things anyone cares about: what was decided, who owns what, what's at risk, what's next. Free-form summarisation misses this pattern half the time. This app forces the LLM to output a fixed JSON schema and renders it as clean Markdown, so every meeting produces the same shape of output.

## Flow

```
Audio file  ─┐
             ├──▶  Whisper transcription  ──▶  GPT structured JSON  ──▶  Markdown + DOCX
Transcript ──┘
```

Audio route uses `whisper-1`. Text route skips straight to summarisation. Both end at the same JSON schema and the same output surface.

## Design choices worth flagging

- **Structured JSON, not free-form.** The chat prompt returns a fixed schema (`summary`, `decisions`, `action_items[]`, `risks_or_blockers`, `next_steps`). Missing values are `"TBD"`, never `null`. This is what makes the output usable downstream (importable to Notion, Linear, a spreadsheet).
- **Two-stage pipeline, one output shape.** Audio and pasted transcripts converge on the same generator. Adding a new input (calendar transcript, Zoom API dump) means one function, not a fork.
- **DOCX export via python-docx.** Downloadable file, no cloud round-trip.
- **`gpt-4o-mini` by default.** Cost-to-quality tradeoff for a task where the model just has to structure information it already has. Configurable via env.

## Output schema

```json
{
  "meeting_title": "string",
  "meeting_date": "YYYY-MM-DD",
  "attendees": ["string"],
  "summary": ["string"],
  "decisions": ["string"],
  "action_items": [{ "owner": "string", "task": "string", "due_date": "string" }],
  "risks_or_blockers": ["string"],
  "next_steps": ["string"]
}
```

## Run it

```bash
git clone https://github.com/Nebiyu-6249/meeting-minute-generator.git
cd meeting-minute-generator
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env  # set OPENAI_API_KEY

uvicorn app.main:app --reload --port 8000
```

Or with Docker:

```bash
docker build -t meeting-minute-generator .
docker run --rm -p 8000:8000 --env-file .env meeting-minute-generator
```

Web UI at http://localhost:8000, health at `/healthz`.

## API

Text route, skips transcription:

```bash
curl -X POST http://localhost:8000/api/minutes/text \
  -H "Content-Type: application/json" \
  -d '{"transcript":"...", "meeting_title":"Weekly Standup", "attendees":["Aisha","Omar"]}'
```

Audio route, multipart upload:

```bash
curl -X POST http://localhost:8000/api/minutes/audio \
  -F "file=@meeting.m4a" \
  -F "meeting_title=Weekly Standup" \
  -F "attendees=Aisha, Omar"
```

Both return `{ transcript, minutes_json, minutes_markdown }`.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `OPENAI_API_KEY` | required | OpenAI API key |
| `OPENAI_CHAT_MODEL` | `gpt-4o-mini` | Structuring model |
| `OPENAI_TRANSCRIBE_MODEL` | `whisper-1` | Transcription model |
| `MAX_AUDIO_MB` | `50` | Upload size cap |

## Known limits

- Audio and transcripts are sent to OpenAI. Not appropriate for confidential meetings without additional controls.
- No speaker diarisation. If who-said-what matters, transcribe with a speaker-aware model first (AssemblyAI, Deepgram) and paste the transcript.
- No auth on the download route. If you deploy this publicly, add authentication and clean up `tmp_outputs/`.
- JSON output can occasionally fail schema. Retry with a more capable model or a shorter transcript.

## What I'd build next

- Speaker-aware transcription so action items get real owners
- Slack and Notion integrations so the minutes land where the team already works
- Vector-index the transcript so you can query the meeting later ("what did we decide about pricing?")
- Cost tracking per meeting (audio minutes + tokens) so users can see what a meeting actually costs

## Why this exists

Built as the summarisation core for internal tooling I was working on. The public version keeps the important parts (structured output, two-input pipeline, DOCX export) and strips the org-specific parts. The schema is what makes it usable at any scale.

## Author

Nebiyu Gemedu, AI developer in the UAE. [Profile](https://github.com/Nebiyu-6249) · [LinkedIn](https://linkedin.com/in/YOUR-HANDLE) · [Portfolio](https://YOUR-PORTFOLIO)
