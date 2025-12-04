gcloud config set project YOUR_GCP_PROJECT_ID

gcloud builds submit \
  --tag gcr.io/YOUR_GCP_PROJECT_ID/fraud-intel-backend \
  ./  # we built Dockerfile path with context root, or use ./backend if you prefer

gcloud run deploy fraud-intel-backend \
  --image gcr.io/YOUR_GCP_PROJECT_ID/fraud-intel-backend \
  --platform managed \
  --region YOUR_REGION \
  --allow-unauthenticated \
  --memory 1Gi \
  --cpu 1
