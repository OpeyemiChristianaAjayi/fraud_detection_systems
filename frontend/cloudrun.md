gcloud builds submit \
  --tag gcr.io/YOUR_GCP_PROJECT_ID/fraud-intel-frontend \
  ./  

gcloud run deploy fraud-intel-frontend \
  --image gcr.io/YOUR_GCP_PROJECT_ID/fraud-intel-frontend \
  --platform managed \
  --region YOUR_REGION \
  --allow-unauthenticated \
  --memory 1Gi \
  --cpu 1 \
  --set-env-vars BACKEND_URL=https://fraud-intel-backend-xxxxxx-uc.a.run.app
