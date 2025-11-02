"""Programmatic runner for the FastAPI app.

Use this script to start the backend with the correct imported app object
to avoid uvicorn import-path ambiguity in different working directories.
"""
import uvicorn

from main import app


if __name__ == "__main__":
    # Use reload=True to watch for file changes and ensure fresh imports
    # Pass "main:app" as string to force module reload
    uvicorn.run("main:app", host="0.0.0.0", port=8000, log_level="info", reload=True)
