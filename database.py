from google.cloud import firestore
import os

# The project ID is usually automatically detected in Cloud Run or via ADC.
# If needed, can be set via env var, but normally empty init works if logged in.
PROJECT_ID = os.environ.get("GOOGLE_CLOUD_PROJECT", None)

if PROJECT_ID:
    db = firestore.Client(project=PROJECT_ID)
else:
    # Local fallback or reliance on ADC
    db = firestore.Client()
