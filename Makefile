# Makefile for Chosei-san Clone

# Variables
SERVICE_NAME := chosei-san-clone
REGION := asia-northeast1
PROJECT_ID := $(shell gcloud config get-value project)
SA_NAME := chosei-san-sa
SA_EMAIL := $(SA_NAME)@$(PROJECT_ID).iam.gserviceaccount.com

# Default target
.PHONY: all
all: dev

# Run development server
.PHONY: dev
dev:
	uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Start local MongoDB using Docker
.PHONY: db
db:
	docker run -d --name mongodb -p 27017:27017 mongo:latest || docker start mongodb

# Prepare infrastructure (Service Account & IAM)
.PHONY: prepare
prepare:
	@echo "Detected Project ID: $(PROJECT_ID)"
	@if ! gcloud iam service-accounts describe $(SA_EMAIL) --project $(PROJECT_ID) > /dev/null 2>&1; then \
		echo "Creating Service Account $(SA_NAME)..."; \
		gcloud iam service-accounts create $(SA_NAME) --display-name="Chosei San Service Account" --project $(PROJECT_ID); \
	else \
		echo "Service Account $(SA_EMAIL) already exists."; \
	fi
	@echo "Adding IAM policy binding..."
	gcloud projects add-iam-policy-binding $(PROJECT_ID) \
		--member="serviceAccount:$(SA_EMAIL)" \
		--role="roles/datastore.user" \
		--condition=None --quiet

# Deploy to Cloud Run using Buildpacks
# Requires gcloud SDK to be installed and authenticated
.PHONY: deploy
deploy:
	gcloud run deploy $(SERVICE_NAME) \
		--source . \
		--region $(REGION) \
		--allow-unauthenticated \
		--service-account=$(SA_EMAIL)
