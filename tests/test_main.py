from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from main import app
from models import Event, EventDate, Participant

client = TestClient(app)

@patch("main.db")
def test_home(mock_db):
    """Test the home page renders correctly."""
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]

@patch("main.db")
def test_create_event(mock_db):
    """Test creating a new event."""
    # Setup mock
    mock_collection = MagicMock()
    mock_db.collection.return_value = mock_collection
    
    mock_doc_ref = MagicMock()
    mock_doc_ref.id = "test_event_id"
    # main.py does: update_time, doc_ref = db.collection(COLLECTION_NAME).add(event_dict)
    mock_collection.add.return_value = (None, mock_doc_ref)
    
    # Execute request
    response = client.post("/events", data={
        "title": "Test Title",
        "description": "Test Desc",
        "candidate_dates_text": "2023-10-10\n2023-10-11",
        "secret": "mypass"
    }, follow_redirects=False)
    
    # Assertions
    assert response.status_code == 303
    assert response.headers["location"] == "/events/test_event_id"
    mock_db.collection.assert_called_with("events")
    mock_collection.add.assert_called_once()
    
    # Check the data that was added
    args, kwargs = mock_collection.add.call_args
    added_event_dict = args[0]
    assert added_event_dict["title"] == "Test Title"
    assert added_event_dict["description"] == "Test Desc"
    assert added_event_dict["secret"] == "mypass"
    assert len(added_event_dict["candidate_dates"]) == 2

@patch("main.db")
def test_view_event(mock_db):
    """Test viewing an existing event."""
    mock_collection = MagicMock()
    mock_db.collection.return_value = mock_collection
    mock_document = MagicMock()
    mock_collection.document.return_value = mock_document
    
    mock_doc_snapshot = MagicMock()
    mock_doc_snapshot.exists = True
    mock_doc_snapshot.id = "test_event_id"
    
    mock_event = Event(
        title="Test Title",
        candidate_dates=[EventDate(date_text="2023-10-10")]
    )
    mock_doc_snapshot.to_dict.return_value = mock_event.model_dump(exclude={"id"})
    mock_document.get.return_value = mock_doc_snapshot
    
    response = client.get("/events/test_event_id")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]

@patch("main.db")
def test_view_event_not_found(mock_db):
    """Test viewing an event that does not exist."""
    mock_collection = MagicMock()
    mock_db.collection.return_value = mock_collection
    mock_document = MagicMock()
    mock_collection.document.return_value = mock_document
    
    mock_doc_snapshot = MagicMock()
    mock_doc_snapshot.exists = False
    mock_document.get.return_value = mock_doc_snapshot
    
    response = client.get("/events/nonexistent_id")
    assert response.status_code == 404

@patch("main.firestore")
@patch("main.db")
def test_add_participant(mock_db, mock_firestore):
    """Test adding a participant to an event."""
    mock_collection = MagicMock()
    mock_db.collection.return_value = mock_collection
    mock_document = MagicMock()
    mock_collection.document.return_value = mock_document
    
    mock_doc_snapshot = MagicMock()
    mock_doc_snapshot.exists = True
    mock_doc_snapshot.id = "test_event_id"
    
    dt = EventDate(id="date_1", date_text="2023-10-10")
    mock_event = Event(
        title="Test Title",
        candidate_dates=[dt],
        is_closed=False
    )
    mock_doc_snapshot.to_dict.return_value = mock_event.model_dump(exclude={"id"})
    mock_document.get.return_value = mock_doc_snapshot
    
    response = client.post("/events/test_event_id/participate", data={
        "name": "Alice",
        "status_date_1": "2",
        "comment": "hello"
    }, follow_redirects=False)
    
    assert response.status_code == 303
    assert response.headers["location"] == "/events/test_event_id"
    mock_document.update.assert_called_once()
    
    # Verify participant is added using firestore.ArrayUnion
    args, kwargs = mock_document.update.call_args
    assert "participants" in args[0]
    mock_firestore.ArrayUnion.assert_called_once()

@patch("main.db")
def test_close_event_success(mock_db):
    """Test closing an event with correct secret."""
    mock_collection = MagicMock()
    mock_db.collection.return_value = mock_collection
    mock_document = MagicMock()
    mock_collection.document.return_value = mock_document
    
    mock_doc_snapshot = MagicMock()
    mock_doc_snapshot.exists = True
    mock_doc_snapshot.id = "test_event_id"
    
    mock_event = Event(
        title="Test Title",
        secret="mypassword"
    )
    mock_doc_snapshot.to_dict.return_value = mock_event.model_dump(exclude={"id"})
    mock_document.get.return_value = mock_doc_snapshot
    
    response = client.post("/events/test_event_id/close", data={
        "decided_date_id": "date_1",
        "secret": "mypassword"
    }, follow_redirects=False)
    
    assert response.status_code == 303
    assert response.headers["location"] == "/events/test_event_id"
    mock_document.update.assert_called_once_with({
        "is_closed": True,
        "decided_date_id": "date_1"
    })

@patch("main.db")
def test_close_event_wrong_secret(mock_db):
    """Test closing an event fails with wrong secret."""
    mock_collection = MagicMock()
    mock_db.collection.return_value = mock_collection
    mock_document = MagicMock()
    mock_collection.document.return_value = mock_document
    
    mock_doc_snapshot = MagicMock()
    mock_doc_snapshot.exists = True
    mock_doc_snapshot.id = "test_event_id"
    
    mock_event = Event(
        title="Test Title",
        secret="mypassword"
    )
    mock_doc_snapshot.to_dict.return_value = mock_event.model_dump(exclude={"id"})
    mock_document.get.return_value = mock_doc_snapshot
    
    response = client.post("/events/test_event_id/close", data={
        "decided_date_id": "date_1",
        "secret": "wrongpassword"
    }, follow_redirects=False)
    
    assert response.status_code == 401
