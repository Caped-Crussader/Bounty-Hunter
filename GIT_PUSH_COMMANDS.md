================================================================================
🚀 GIT PUSH COMMANDS - READY TO USE
================================================================================

STEP 1: REPLACE "YOUR_REPO_URL" WITH YOUR ACTUAL GITHUB REPOSITORY
-------------------------------------------------------------------

Example repository URLs:
- https://github.com/yourusername/nasa-exoplanet-detector.git
- https://github.com/yourusername/exoplanet-detection-tool.git

================================================================================
OPTION A: FRESH START (New Repository)
================================================================================

# 1. Navigate to project directory
cd C:\Users\kapis\OneDrive\Desktop\NASA_HACKATHON

# 2. Initialize git (if not already done)
git init

# 3. Add all files (respects .gitignore - secrets will NOT be added)
git add .

# 4. Check what will be committed (VERIFY NO .env FILES!)
git status

# 5. Commit
git commit -m "NASA Space Apps 2025: Exoplanet Detection Tool - Complete Implementation"

# 6. Add your GitHub repository (REPLACE YOUR_REPO_URL!)
git remote add origin YOUR_REPO_URL

# Example:
# git remote add origin https://github.com/yourusername/nasa-exoplanet.git

# 7. Set branch to main
git branch -M main

# 8. Push to GitHub
git push -u origin main

# DONE! Check your GitHub repository in browser

================================================================================
OPTION B: UPDATE EXISTING REPOSITORY
================================================================================

# 1. Navigate to project directory
cd C:\Users\kapis\OneDrive\Desktop\NASA_HACKATHON

# 2. Add all files
git add .

# 3. Check what will be committed (VERIFY NO .env FILES!)
git status

# 4. Commit with message
git commit -m "Complete implementation with all features and tests"

# 5. Push to GitHub
git push

# DONE!

================================================================================
COPY-PASTE READY COMMANDS (Just replace YOUR_REPO_URL)
================================================================================

# ALL-IN-ONE COMMAND BLOCK:
cd C:\Users\kapis\OneDrive\Desktop\NASA_HACKATHON; `
git init; `
git add .; `
git status; `
git commit -m "NASA Space Apps 2025: Complete Exoplanet Detection Tool"; `
git remote add origin YOUR_REPO_URL; `
git branch -M main; `
git push -u origin main

# REPLACE THIS LINE BEFORE RUNNING:
# git remote add origin YOUR_REPO_URL
# 
# WITH YOUR ACTUAL REPO, EXAMPLE:
# git remote add origin https://github.com/yourusername/nasa-exoplanet.git

================================================================================
VERIFICATION CHECKLIST
================================================================================

BEFORE YOU RUN git push, verify:

☐ You replaced YOUR_REPO_URL with actual GitHub repository URL
☐ Run 'git status' and verify:
   ✓ No .env files listed
   ✓ No model.pkl listed (too large)
   ✓ No node_modules/ listed
   ✓ No .venv/ listed
   ✓ No __pycache__/ listed

If you see any of the above, they should show as "Untracked files" in red,
which means .gitignore is working correctly and they WON'T be pushed.

================================================================================
WHAT WILL BE PUSHED (Automatically filtered by .gitignore)
================================================================================

✅ WILL BE PUSHED:
- All source code (.py, .tsx, .ts, .jsx, .js)
- package.json, requirements.txt
- Dockerfile, compose.yml, docker-compose.yml
- All .md documentation files
- Test files (.py test files)
- Config files (tsconfig.json, vite.config.ts, etc.)
- .gitignore files
- .env.example files (templates only)
- public/ folder contents
- migrations/ folder

❌ WILL NOT BE PUSHED (Blocked by .gitignore):
- .env files (SECRETS!)
- node_modules/ (too large)
- .venv/ (Python environment)
- model.pkl (too large - deploy to Cloud Storage)
- checkpoints/ (too large)
- __pycache__/ (Python cache)
- *.pyc files
- dist/ folders
- *.log files
- backups/ folder

================================================================================
TROUBLESHOOTING
================================================================================

ERROR: "remote origin already exists"
-------------------------------------
git remote remove origin
git remote add origin YOUR_REPO_URL
git push -u origin main

ERROR: "fatal: not a git repository"
------------------------------------
git init
git add .
git commit -m "Initial commit"
git remote add origin YOUR_REPO_URL
git push -u origin main

ERROR: "failed to push some refs"
---------------------------------
# Pull first, then push
git pull origin main --allow-unrelated-histories
git push -u origin main

ERROR: "Permission denied (publickey)"
--------------------------------------
# Use HTTPS instead of SSH, or set up SSH keys
# HTTPS URL example: https://github.com/username/repo.git
# SSH URL example: git@github.com:username/repo.git

ERROR: "file is too large"
--------------------------
# Add the file to .gitignore
echo "path/to/large/file" >> .gitignore
git rm --cached path/to/large/file
git commit -m "Remove large file"
git push

================================================================================
QUICK REFERENCE: YOUR REPOSITORY URL
================================================================================

After creating a repository on GitHub, you'll see a URL like:

https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git

COPY THAT URL and replace YOUR_REPO_URL in the commands above.

Example:
If your GitHub username is "johnsmith" and repo is "nasa-exoplanet":
https://github.com/johnsmith/nasa-exoplanet.git

================================================================================
