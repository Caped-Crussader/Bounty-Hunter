import os
import sys

# Prevent Python from writing .pyc files
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'

# Clear any cached imports
if 'main' in sys.modules:
    del sys.modules['main']

# Now import and run
import uvicorn
uvicorn.run("main:app", host="0.0.0.0", port=8000, log_level="info", reload=True)
