from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.services.openai_service import OpenAIService


MINUTES_SYSTEM_PROMPT = """You are an expert executive assistant.

Task:
Convert a meeting transcript into structured meeting minutes.

Output MUST be a single JSON object with this schema:
{
  "meeting_title": string,
  "meeting_date": string,             // use provided date or infer; YYYY-MM-DD preferred
  "attendees": [string],              // use provided list when available; otherwise infer from transcript if possible
  "summary": [string],                // 3-7 bullet items
  "decisions": [string],              // bullet list (can be empty)
  "action_items": [                   // can be empty
    {"owner": string, "task": string, "due_date": string}
  ],
  "risks_or_blockers": [string],       // can be empty
  "next_steps": [string]               // 2-6 bullet items
}

Rules:
- Be concise but specific.
- If a field is unknown, use "TBD" (not null).
- Do NOT include any additional keys.
"""


def build_user_prompt(
    transcript: str,
    meeting_title: Optional[str] = None,
    meeting_date: Optional[str] = None,
    attendees: Optional[List[str]] = None,
) -> str:
    title = meeting_title or "TBD"
    mdate = meeting_date or "TBD"
    att = ", ".join(attendees) if attendees else "TBD"

    return f"""Meeting title: {title}
Meeting date: {mdate}
Attendees (if known): {att}

Transcript:
"""
{transcript}
"""
"""


def minutes_json(
    transcript: str,
    meeting_title: Optional[str] = None,
    meeting_date: Optional[str] = None,
    attendees: Optional[List[str]] = None,
    client: Optional[OpenAIService] = None,
) -> Dict[str, Any]:
    client = client or OpenAIService()
    user_prompt = build_user_prompt(transcript, meeting_title, meeting_date, attendees)
    return client.chat_json(MINUTES_SYSTEM_PROMPT, user_prompt)


def minutes_markdown(minutes: Dict[str, Any]) -> str:
    title = minutes.get("meeting_title", "Meeting")
    mdate = minutes.get("meeting_date", "TBD")
    attendees = minutes.get("attendees", [])
    summary = minutes.get("summary", [])
    decisions = minutes.get("decisions", [])
    action_items = minutes.get("action_items", [])
    risks = minutes.get("risks_or_blockers", [])
    next_steps = minutes.get("next_steps", [])

    md: list[str] = []
    md.append(f"# Meeting Minutes: {title}")
    md.append(f"**Date:** {mdate}")
    if attendees:
        md.append(f"**Attendees:** {', '.join(attendees)}")
    md.append("")
    md.append("## Summary")
    for s in summary:
        md.append(f"- {s}")
    md.append("")
    md.append("## Decisions")
    if decisions:
        for d in decisions:
            md.append(f"- {d}")
    else:
        md.append("- (None recorded)")
    md.append("")
    md.append("## Action Items")
    if action_items:
        md.append("| Owner | Task | Due |\n|---|---|---|")
        for a in action_items:
            owner = a.get("owner", "TBD")
            task = a.get("task", "TBD")
            due = a.get("due_date", "TBD")
            md.append(f"| {owner} | {task} | {due} |")
    else:
        md.append("- (None recorded)")
    md.append("")
    md.append("## Risks / Blockers")
    if risks:
        for r in risks:
            md.append(f"- {r}")
    else:
        md.append("- (None recorded)")
    md.append("")
    md.append("## Next Steps")
    for n in next_steps:
        md.append(f"- {n}")
    return "\n".join(md)
