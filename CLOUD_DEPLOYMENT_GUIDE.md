================================================================================
☁️ GOOGLE CLOUD DEPLOYMENT GUIDE
================================================================================

OVERVIEW
--------
Backend → Google Cloud Run (serverless containers)
Frontend → Google Cloud Run (serverless containers)
Database → Google Cloud SQL (PostgreSQL) OR Supabase
Model Files → Google Cloud Storage

================================================================================
STEP 1: PREPARE GOOGLE CLOUD PROJECT
================================================================================

1. Create GCP Project:
   - Go to: https://console.cloud.google.com/
   - Create new project: "nasa-exoplanet-detection"
   - Note your PROJECT_ID

2. Enable APIs:
   gcloud services enable run.googleapis.com
   gcloud services enable cloudbuild.googleapis.com
   gcloud services enable storage-api.googleapis.com
   gcloud services enable sqladmin.googleapis.com

3. Install gcloud CLI (if not installed):
   https://cloud.google.com/sdk/docs/install

4. Authenticate:
   gcloud auth login
   gcloud config set project YOUR_PROJECT_ID

================================================================================
STEP 2: BACKEND DEPLOYMENT TO CLOUD RUN
================================================================================

FILES TO DEPLOY:
  ✅ backend/main.py
  ✅ backend/requirements.txt
  ✅ backend/Dockerfile
  ✅ backend/migrations/ (SQL files)
  ⚠️  model.pkl (upload to Cloud Storage separately)

DEPLOYMENT STEPS:

A. Upload Model to Cloud Storage
---------------------------------
# Create bucket
gsutil mb gs://YOUR_PROJECT_ID-models

# Upload model
gsutil cp backend/model.pkl gs://YOUR_PROJECT_ID-models/model.pkl

# Make it accessible (or use signed URLs for security)
gsutil iam ch allUsers:objectViewer gs://YOUR_PROJECT_ID-models

# Update code to download from Cloud Storage in main.py startup


B. Set Up Secrets (DO NOT hardcode!)
-------------------------------------
# Database URL
echo -n "postgresql://user:password@host:5432/dbname" | \
  gcloud secrets create DATABASE_URL --data-file=-

# Supabase (if using)
echo -n "your_supabase_url" | \
  gcloud secrets create SUPABASE_URL --data-file=-

echo -n "your_anon_key" | \
  gcloud secrets create SUPABASE_ANON_KEY --data-file=-


C. Deploy Backend to Cloud Run
-------------------------------
cd backend

# Build and deploy in one command
gcloud run deploy exoplanet-backend \
  --source . \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars "MODEL_SERVICE_URL=http://model-service:8500" \
  --set-secrets "DATABASE_URL=DATABASE_URL:latest" \
  --memory 2Gi \
  --cpu 2 \
  --timeout 300

# Note the URL output, e.g.: https://exoplanet-backend-xyz.run.app

ALTERNATIVE: Build Docker image first
--------------------------------------
# Build
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/exoplanet-backend

# Deploy
gcloud run deploy exoplanet-backend \
  --image gcr.io/YOUR_PROJECT_ID/exoplanet-backend \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-secrets "DATABASE_URL=DATABASE_URL:latest"


D. Test Backend Deployment
---------------------------
# Get the URL
BACKEND_URL=$(gcloud run services describe exoplanet-backend \
  --region us-central1 --format 'value(status.url)')

# Test health endpoint
curl $BACKEND_URL/health

# Test prediction
curl -X POST $BACKEND_URL/predict \
  -H "Content-Type: application/json" \
  -d '{"features": [1,2,3,4,5,6,7,8,9,10]}'

================================================================================
STEP 3: FRONTEND DEPLOYMENT TO CLOUD RUN
================================================================================

FILES TO DEPLOY:
  ✅ frontend/src/
  ✅ frontend/public/
  ✅ frontend/package.json
  ✅ frontend/Dockerfile
  ✅ frontend/nginx.conf
  ✅ frontend/vite.config.ts
  ✅ All config files

DEPLOYMENT STEPS:

A. Update Environment Variable
-------------------------------
# Create .env.production (DO NOT commit this!)
cd frontend
echo "VITE_API_URL=https://exoplanet-backend-xyz.run.app" > .env.production


B. Deploy Frontend to Cloud Run
--------------------------------
cd frontend

# Build and deploy
gcloud run deploy exoplanet-frontend \
  --source . \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars "VITE_API_URL=https://YOUR_BACKEND_URL" \
  --memory 512Mi \
  --cpu 1

# Note the URL, e.g.: https://exoplanet-frontend-abc.run.app


C. Test Frontend Deployment
----------------------------
# Visit in browser
FRONTEND_URL=$(gcloud run services describe exoplanet-frontend \
  --region us-central1 --format 'value(status.url)')

echo "Visit: $FRONTEND_URL"

================================================================================
STEP 4: DATABASE SETUP (OPTIONAL)
================================================================================

OPTION 1: Cloud SQL (PostgreSQL)
---------------------------------
# Create instance
gcloud sql instances create exoplanet-db \
  --database-version=POSTGRES_15 \
  --tier=db-f1-micro \
  --region=us-central1

# Create database
gcloud sql databases create exoplanet --instance=exoplanet-db

# Create user
gcloud sql users create dbuser \
  --instance=exoplanet-db \
  --password=SECURE_PASSWORD

# Get connection name
gcloud sql instances describe exoplanet-db --format='value(connectionName)'

# Update DATABASE_URL secret with Cloud SQL connection string


OPTION 2: Use Supabase (Easier)
--------------------------------
- Keep using your existing Supabase database
- Just add Supabase credentials to Cloud Secrets
- No additional setup needed!

================================================================================
STEP 5: MODEL SERVICE (TENSORFLOW) DEPLOYMENT
================================================================================

If using the TensorFlow 1.x model service:

cd backend/model_service

# Upload checkpoints to Cloud Storage
gsutil -m cp -r ../checkpoints/ gs://YOUR_PROJECT_ID-models/checkpoints/

# Deploy model service
gcloud run deploy exoplanet-model-service \
  --source . \
  --platform managed \
  --region us-central1 \
  --memory 4Gi \
  --cpu 4 \
  --timeout 600

# Update backend MODEL_SERVICE_URL to point to this service

================================================================================
STEP 6: CONFIGURE CUSTOM DOMAIN (OPTIONAL)
================================================================================

1. Add domain in Cloud Run:
   gcloud run domain-mappings create \
     --service exoplanet-frontend \
     --domain your-domain.com \
     --region us-central1

2. Configure DNS:
   - Add CNAME record pointing to ghs.googlehosted.com

================================================================================
STEP 7: MONITORING & LOGGING
================================================================================

View Logs:
----------
# Backend logs
gcloud run logs read exoplanet-backend --limit 50

# Frontend logs
gcloud run logs read exoplanet-frontend --limit 50

Set Up Alerts:
--------------
- Go to Cloud Console → Monitoring
- Create alerts for:
  - High error rate
  - Slow response times
  - Memory/CPU usage

================================================================================
STEP 8: CI/CD (OPTIONAL BUT RECOMMENDED)
================================================================================

Create .github/workflows/deploy.yml:

```yaml
name: Deploy to Cloud Run

on:
  push:
    branches: [main]

jobs:
  deploy-backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - uses: google-github-actions/auth@v1
        with:
          credentials_json: ${{ secrets.GCP_SA_KEY }}
      
      - name: Deploy Backend
        run: |
          gcloud run deploy exoplanet-backend \
            --source ./backend \
            --region us-central1

  deploy-frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - uses: google-github-actions/auth@v1
        with:
          credentials_json: ${{ secrets.GCP_SA_KEY }}
      
      - name: Deploy Frontend
        run: |
          gcloud run deploy exoplanet-frontend \
            --source ./frontend \
            --region us-central1
```

================================================================================
DEPLOYMENT CHECKLIST
================================================================================

BEFORE DEPLOYING:
☐ Remove all hardcoded secrets from code
☐ Create .env.example files (not .env!)
☐ Update .gitignore files
☐ Test locally with Docker
☐ Run all tests (comprehensive_test.py)
☐ Update README files

BACKEND:
☐ Upload model.pkl to Cloud Storage
☐ Set up Cloud Secrets for DATABASE_URL
☐ Deploy backend to Cloud Run
☐ Test /health endpoint
☐ Test /predict endpoint
☐ Check logs for errors

FRONTEND:
☐ Update VITE_API_URL to backend URL
☐ Build frontend locally first (npm run build)
☐ Deploy frontend to Cloud Run
☐ Test in browser
☐ Check API connectivity

POST-DEPLOYMENT:
☐ Test all features end-to-end
☐ Set up monitoring/alerts
☐ Configure custom domain (optional)
☐ Set up CI/CD (optional)
☐ Document the deployment URLs

================================================================================
COST ESTIMATION (Free Tier)
================================================================================

Cloud Run:
- First 2 million requests/month: FREE
- Your usage will likely stay in free tier

Cloud Storage:
- 5GB storage: FREE
- Model file ~10MB: FREE

Cloud SQL (if used):
- db-f1-micro: ~$10/month
- OR use Supabase free tier: FREE

Total: $0-10/month for NASA Hackathon project

================================================================================
USEFUL COMMANDS
================================================================================

# View all services
gcloud run services list

# Delete a service
gcloud run services delete SERVICE_NAME --region us-central1

# View service details
gcloud run services describe SERVICE_NAME --region us-central1

# Update environment variable
gcloud run services update SERVICE_NAME \
  --set-env-vars "KEY=VALUE" \
  --region us-central1

# Scale service
gcloud run services update SERVICE_NAME \
  --max-instances 10 \
  --region us-central1

# View costs
gcloud billing accounts list
# Then visit: https://console.cloud.google.com/billing

================================================================================
