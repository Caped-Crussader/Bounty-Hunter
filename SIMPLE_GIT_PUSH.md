================================================================================
📝 SIMPLE COPY-PASTE GIT COMMANDS
================================================================================

STEP 1: CREATE REPOSITORY ON GITHUB
------------------------------------
1. Go to: https://github.com/new
2. Repository name: nasa-exoplanet-detection (or your choice)
3. Make it Public or Private
4. DO NOT initialize with README (we already have files)
5. Click "Create repository"
6. COPY the repository URL shown (ends with .git)

================================================================================
STEP 2: COPY-PASTE THESE COMMANDS
================================================================================

Open PowerShell in your project folder and run these commands one by one.
REPLACE the URL in command #6 with your actual GitHub repository URL.

# 1. Navigate to project
cd C:\Users\kapis\OneDrive\Desktop\NASA_HACKATHON

# 2. Initialize git (if needed)
git init

# 3. Add all files
git add .

# 4. CHECK - Verify no .env files (should see "Untracked files" in red if present)
git status

# 5. Commit
git commit -m "NASA Space Apps 2025: Exoplanet Detection Tool"

# 6. Add your repository (⚠️ REPLACE THIS URL!)
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git

# 7. Set main branch
git branch -M main

# 8. Push to GitHub
git push -u origin main

# DONE! Check your repository on GitHub

================================================================================
EVEN SIMPLER: USE THE AUTOMATED SCRIPT
================================================================================

We created a PowerShell script that does everything for you!

1. Edit this file: git-push.ps1
   - Change line 11 to your GitHub repository URL

2. Run the script:
   .\git-push.ps1

The script will:
✅ Check for security issues (.env files)
✅ Add all files automatically
✅ Create a detailed commit message
✅ Push to GitHub
✅ Show you what was pushed and what was excluded

================================================================================
EXAMPLE WITH REAL REPOSITORY URL
================================================================================

Let's say your GitHub username is "astronomer99" and you named your
repository "exoplanet-detector". Your commands would be:

cd C:\Users\kapis\OneDrive\Desktop\NASA_HACKATHON
git init
git add .
git status
git commit -m "NASA Space Apps 2025: Exoplanet Detection Tool"
git remote add origin https://github.com/astronomer99/exoplanet-detector.git
git branch -M main
git push -u origin main

================================================================================
QUICK SECURITY CHECK
================================================================================

Before pushing, run this to verify no secrets:

git status | Select-String ".env"

If this shows .env files in GREEN (staged), STOP and add them to .gitignore!
If it shows them in RED (untracked), you're good - they won't be pushed.

================================================================================
WHAT GETS PUSHED (SUMMARY)
================================================================================

✅ YES - These WILL be pushed:
   • All .py files (Python source code)
   • All .tsx, .ts, .jsx, .js files (Frontend code)
   • package.json, requirements.txt
   • Dockerfile, compose.yml
   • All .md documentation files
   • Test files
   • .env.example (templates only!)
   • Config files (vite.config.ts, tsconfig.json, etc.)

❌ NO - These will NOT be pushed:
   • .env (secrets!)
   • node_modules/ (will reinstall via npm install)
   • .venv/ (will reinstall via pip install)
   • model.pkl (deploy to Cloud Storage)
   • __pycache__/ (Python cache)
   • dist/ (build output)

================================================================================
