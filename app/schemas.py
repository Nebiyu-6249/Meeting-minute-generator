from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


class MinutesRequest(BaseModel):
    transcript: str = Field(..., min_length=1)
    meeting_title: Optional[str] = None
    meeting_date: Optional[str] = None  # YYYY-MM-DD preferred
    attendees: Optional[List[str]] = None


class MinutesResponse(BaseModel):
    transcript: str
    minutes_json: Dict[str, Any]
    minutes_markdown: str


class BrochureError(BaseModel):
    detail: str
