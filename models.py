from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from datetime import datetime
import uuid

def generate_id():
    return str(uuid.uuid4())

class Availability(BaseModel):
    # Map of date_id to status (0: X, 1: △, 2: O)
    status: Dict[str, int] = {}

class Participant(BaseModel):
    id: str = Field(default_factory=generate_id)
    name: str
    comment: Optional[str] = None
    availability: Dict[str, int] = {} # Key is date_id, value is status code

class EventDate(BaseModel):
    id: str = Field(default_factory=generate_id)
    date_text: str

class Event(BaseModel):
    id: Optional[str] = None # Firestore ID is separate, but we populate it on read
    title: str
    description: Optional[str] = None
    candidate_dates: List[EventDate] = []
    participants: List[Participant] = []
    created_at: datetime = Field(default_factory=datetime.now)
    is_closed: bool = False
    decided_date_id: Optional[str] = None
    secret: Optional[str] = None

class EventCreate(BaseModel):
    title: str
    description: Optional[str] = None
    candidate_dates_text: str # Raw text input from user
