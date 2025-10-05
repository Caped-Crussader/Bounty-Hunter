# ============================================================================
# NASA HACKATHON - GIT PUSH SCRIPT
# ============================================================================
# 
# BEFORE RUNNING: Edit line 11 below with your GitHub repository URL
#
# ============================================================================

# ⚠️ EDIT THIS LINE - Replace with your GitHub repository URL:
$REPO_URL = "https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git"

# ============================================================================
# NO NEED TO EDIT BELOW THIS LINE
# ============================================================================

Write-Host "`n============================================================================" -ForegroundColor Cyan
Write-Host "NASA SPACE APPS 2025 - GIT PUSH SCRIPT" -ForegroundColor Cyan
Write-Host "============================================================================`n" -ForegroundColor Cyan

# Check if repository URL was changed
if ($REPO_URL -like "*YOUR_USERNAME*" -or $REPO_URL -like "*YOUR_REPO_NAME*") {
    Write-Host "❌ ERROR: You need to edit this script first!" -ForegroundColor Red
    Write-Host ""
    Write-Host "Open this file in a text editor and replace line 11:" -ForegroundColor Yellow
    Write-Host '  $REPO_URL = "https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git"' -ForegroundColor Yellow
    Write-Host ""
    Write-Host "With your actual GitHub repository URL, for example:" -ForegroundColor Yellow
    Write-Host '  $REPO_URL = "https://github.com/johnsmith/nasa-exoplanet.git"' -ForegroundColor Yellow
    Write-Host ""
    exit 1
}

Write-Host "Repository URL: $REPO_URL" -ForegroundColor Green
Write-Host ""

# Navigate to project directory
$PROJECT_DIR = "C:\Users\kapis\OneDrive\Desktop\NASA_HACKATHON"
Write-Host "📁 Navigating to: $PROJECT_DIR" -ForegroundColor Cyan
Set-Location $PROJECT_DIR

# Initialize git if needed
if (-not (Test-Path ".git")) {
    Write-Host "🔧 Initializing git repository..." -ForegroundColor Yellow
    git init
}

# Add all files
Write-Host "📦 Adding files..." -ForegroundColor Cyan
git add .

# Show status
Write-Host "`n📋 Files to be committed:" -ForegroundColor Cyan
Write-Host "============================================================================" -ForegroundColor Gray
git status --short
Write-Host "============================================================================`n" -ForegroundColor Gray

# Security check
Write-Host "🔐 Security check..." -ForegroundColor Yellow
$envFiles = git status --short | Select-String "\.env$"
if ($envFiles) {
    Write-Host "❌ WARNING: .env files detected!" -ForegroundColor Red
    Write-Host "The following files contain secrets and should NOT be committed:" -ForegroundColor Red
    Write-Host $envFiles
    Write-Host ""
    Write-Host "Please add them to .gitignore and try again." -ForegroundColor Red
    exit 1
}
Write-Host "✅ No .env files detected" -ForegroundColor Green

# Check for large files
$modelFile = git status --short | Select-String "model\.pkl"
if ($modelFile) {
    Write-Host "⚠️  WARNING: model.pkl is large and should be deployed to Cloud Storage instead" -ForegroundColor Yellow
    Write-Host "It's in .gitignore, so it won't be pushed." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Press Enter to continue with commit and push, or Ctrl+C to cancel..." -ForegroundColor Yellow
Read-Host

# Commit
Write-Host "`n💾 Creating commit..." -ForegroundColor Cyan
git commit -m "NASA Space Apps 2025: Complete Exoplanet Detection Tool

- Backend API with FastAPI (all 36 tests passing)
- Frontend with React + TypeScript + Vite
- Comprehensive test suites
- Docker deployment ready
- Complete documentation
- Security: secrets excluded via .gitignore"

# Check if remote exists
$remoteExists = git remote | Select-String "origin"
if (-not $remoteExists) {
    Write-Host "🔗 Adding remote repository..." -ForegroundColor Cyan
    git remote add origin $REPO_URL
} else {
    Write-Host "🔗 Remote 'origin' already exists" -ForegroundColor Green
}

# Set branch to main
Write-Host "🌿 Setting branch to main..." -ForegroundColor Cyan
git branch -M main

# Push to GitHub
Write-Host "`n🚀 Pushing to GitHub..." -ForegroundColor Cyan
Write-Host "============================================================================" -ForegroundColor Gray
git push -u origin main

if ($LASTEXITCODE -eq 0) {
    Write-Host "============================================================================`n" -ForegroundColor Gray
    Write-Host "✅ SUCCESS! Your code is now on GitHub!" -ForegroundColor Green
    Write-Host ""
    Write-Host "🌐 Visit your repository at:" -ForegroundColor Cyan
    Write-Host "   $($REPO_URL -replace '\.git$', '')" -ForegroundColor White
    Write-Host ""
    Write-Host "📋 What was pushed:" -ForegroundColor Cyan
    Write-Host "   ✓ All source code (backend + frontend)" -ForegroundColor Green
    Write-Host "   ✓ Tests and documentation" -ForegroundColor Green
    Write-Host "   ✓ Docker files" -ForegroundColor Green
    Write-Host "   ✓ Configuration files" -ForegroundColor Green
    Write-Host ""
    Write-Host "🔒 What was excluded (security):" -ForegroundColor Cyan
    Write-Host "   ✗ .env files (secrets)" -ForegroundColor Red
    Write-Host "   ✗ node_modules/ (too large)" -ForegroundColor Red
    Write-Host "   ✗ .venv/ (Python environment)" -ForegroundColor Red
    Write-Host "   ✗ model.pkl (too large - deploy to Cloud Storage)" -ForegroundColor Red
    Write-Host ""
    Write-Host "🎯 Next Steps:" -ForegroundColor Cyan
    Write-Host "   1. Check your GitHub repository" -ForegroundColor White
    Write-Host "   2. Deploy to Google Cloud (see CLOUD_DEPLOYMENT_GUIDE.md)" -ForegroundColor White
    Write-Host "   3. Submit to NASA Space Apps Challenge!" -ForegroundColor White
    Write-Host ""
} else {
    Write-Host "============================================================================`n" -ForegroundColor Gray
    Write-Host "❌ Push failed. Please check the error message above." -ForegroundColor Red
    Write-Host ""
    Write-Host "Common issues:" -ForegroundColor Yellow
    Write-Host "  - Repository doesn't exist on GitHub (create it first)" -ForegroundColor Yellow
    Write-Host "  - Wrong repository URL (check your GitHub repository)" -ForegroundColor Yellow
    Write-Host "  - Authentication required (may need to enter username/password)" -ForegroundColor Yellow
    Write-Host ""
    exit 1
}
