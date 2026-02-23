import pytest
from models import Participant, EventDate, Event, EventCreate, Availability, generate_id

def test_generate_id():
    """Test that generated IDs are valid strings and unique."""
    id1 = generate_id()
    id2 = generate_id()
    assert isinstance(id1, str)
    assert id1 != id2
    assert len(id1) > 0

def test_availability_model():
    """Test Availability model default values."""
    avail = Availability()
    assert avail.status == {}
    
    avail_with_data = Availability(status={"date_1": 2, "date_2": 1})
    assert avail_with_data.status["date_1"] == 2

def test_participant_model():
    """Test Participant model defaults and ID generation."""
    p = Participant(name="Alice")
    assert p.name == "Alice"
    assert p.id is not None
    assert p.comment is None
    assert p.availability == {}
    
    p2 = Participant(name="Bob", comment="Hi")
    assert p2.comment == "Hi"
    assert p.id != p2.id

def test_event_date_model():
    """Test EventDate model defaults and ID generation."""
    ed = EventDate(date_text="2023-11-01")
    assert ed.date_text == "2023-11-01"
    assert ed.id is not None

def test_event_model():
    """Test Event model defaults."""
    event = Event(title="My Event")
    assert event.title == "My Event"
    assert event.id is None
    assert event.description is None
    assert event.candidate_dates == []
    assert event.participants == []
    assert event.is_closed is False
    assert event.decided_date_id is None
    assert event.secret is None
    assert event.created_at is not None

def test_event_create_model():
    """Test EventCreate input model."""
    ec = EventCreate(title="New Event", candidate_dates_text="2023-12-01\n2023-12-02")
    assert ec.title == "New Event"
    assert ec.description is None
    assert ec.candidate_dates_text == "2023-12-01\n2023-12-02"
