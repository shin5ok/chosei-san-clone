from fastapi import FastAPI, Request, Form, HTTPException, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from database import db
from models import Event, EventCreate, EventDate, Participant
from google.cloud import firestore
import uuid

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

COLLECTION_NAME = "events"

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("create_event.html", {"request": request})

@app.post("/events", response_class=HTMLResponse)
async def create_event(
    request: Request,
    title: str = Form(...),
    description: str = Form(None),
    candidate_dates_text: str = Form(...),
    secret: str = Form(None)
):
    # Parse candidate dates
    raw_dates = [d.strip() for d in candidate_dates_text.split('\n') if d.strip()]
    
    event_dates = [EventDate(date_text=d) for d in raw_dates]
    
    # Do not set ID here, let Firestore generate it or we generate one
    new_event = Event(
        title=title,
        description=description,
        candidate_dates=event_dates,
        participants=[],
        secret=secret if secret and secret.strip() else None
    )
    
    # Convert to dict, excluding None ID
    event_dict = new_event.model_dump(exclude={"id"})
    # Handle datetime serialization if needed, though Firestore client usually handles datetime objects.
    
    # Add to Firestore
    # Sync call in async path blocking? standard google-cloud-firestore is sync (gRPC).
    # Ideally should use AsyncClient or run in threadpool.
    # For simplicity/speed in this context, we'll use base client.
    # update_time, doc_ref = db.collection(COLLECTION_NAME).add(event_dict)
    
    update_time, doc_ref = db.collection(COLLECTION_NAME).add(event_dict)
    
    return RedirectResponse(url=f"/events/{doc_ref.id}", status_code=303)

@app.get("/events/{event_id}", response_class=HTMLResponse)
async def view_event(request: Request, event_id: str):
    doc_ref = db.collection(COLLECTION_NAME).document(event_id)
    doc = doc_ref.get()
    
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Event not found")
    
    data = doc.to_dict()
    data['id'] = doc.id
    
    event = Event(**data)
    
    # Calculate best dates
    best_date_ids = []
    if len(event.participants) >= 2:
        scores = {}
        for date in event.candidate_dates:
            score = 0
            for p in event.participants:
                status = p.availability.get(date.id, 0)
                # Simple weighting: O=2, △=1, X=0
                if status == 2:
                    score += 2
                elif status == 1:
                    score += 1
            scores[date.id] = score
        
        if scores:
            max_score = max(scores.values())
            # Only highlight if 'some' availability exists (max_score > 0)
            if max_score > 0:
                best_date_ids = [did for did, s in scores.items() if s == max_score]
    
    return templates.TemplateResponse("view_event.html", {
        "request": request,
        "event": event,
        "best_date_ids": best_date_ids,
        "has_secret": bool(event.secret)
    })

@app.post("/events/{event_id}/participate")
async def add_participant(
    request: Request,
    event_id: str,
    name: str = Form(...),
    comment: str = Form(None),
    participant_id: str = Form(None)
):
    form_data = await request.form()
    availability = {}
    
    doc_ref = db.collection(COLLECTION_NAME).document(event_id)
    doc = doc_ref.get()
    
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Reconstruct event to get date IDs
    data = doc.to_dict()
    data['id'] = doc.id
    event = Event(**data)
    
    if event.is_closed:
        raise HTTPException(status_code=400, detail="Event is closed for registration")
    
    for date in event.candidate_dates:
        field_name = f"status_{date.id}"
        if field_name in form_data:
            availability[date.id] = int(form_data[field_name])
    
    if participant_id:
        # Update existing participant
        updated_participants = []
        found = False
        for p in event.participants:
            if p.id == participant_id:
                # Update this participant
                # Create a new Participant object to ensure validation, but keep ID
                updated_p = Participant(
                    id=participant_id,
                    name=name,
                    comment=comment,
                    availability=availability
                )
                updated_participants.append(updated_p)
                found = True
            else:
                updated_participants.append(p)
        
        if found:
            # We need to dump the list of models to dicts for Firestore
            participants_data = [p.model_dump() for p in updated_participants]
            doc_ref.update({"participants": participants_data})
        else:
            # Fallback if ID provided but not found (shouldn't happen normally)
            new_participant = Participant(
                name=name,
                comment=comment,
                availability=availability
            )
            doc_ref.update({
                "participants": firestore.ArrayUnion([new_participant.model_dump()])
            })
            
    else:
        # New participant
        new_participant = Participant(
            name=name,
            comment=comment,
            availability=availability
        )
        
        doc_ref.update({
            "participants": firestore.ArrayUnion([new_participant.model_dump()])
        })
    
    return RedirectResponse(url=f"/events/{event_id}", status_code=303)

@app.post("/events/{event_id}/participants/delete")
async def delete_participant(
    request: Request,
    event_id: str,
    participant_id: str = Form(...)
):
    doc_ref = db.collection(COLLECTION_NAME).document(event_id)
    doc = doc_ref.get()
    
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Event not found")
    
    data = doc.to_dict()
    data['id'] = doc.id
    event = Event(**data)
    
    # Filter out the participant to delete
    original_count = len(event.participants)
    updated_participants = [p for p in event.participants if p.id != participant_id]
    
    
    if len(updated_participants) < original_count:
        # We need to dump the list of models to dicts for Firestore
        participants_data = [p.model_dump() for p in updated_participants]
        doc_ref.update({"participants": participants_data})
        
    return RedirectResponse(url=f"/events/{event_id}", status_code=303)

@app.post("/events/{event_id}/close")
async def close_event(
    request: Request,
    event_id: str,
    decided_date_id: str = Form(...),
    secret: str = Form(None)
):
    doc_ref = db.collection(COLLECTION_NAME).document(event_id)
    doc = doc_ref.get()
    
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Event not found")
        
    data = doc.to_dict()
    data['id'] = doc.id
    event = Event(**data)
    
    if event.secret:
        if not secret or secret != event.secret:
             # Basic 401 response/page for now, ideally show error in UI
             raise HTTPException(status_code=401, detail="Incorrect secret password")
        
    doc_ref.update({
        "is_closed": True,
        "decided_date_id": decided_date_id
    })
    
    return RedirectResponse(url=f"/events/{event_id}", status_code=303)
