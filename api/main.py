"""
FastAPI main application entry point.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
from .upload import router as upload_router
from .chat import router as chat_router

# Create FastAPI app
app = FastAPI(
    title="Business Operations AI",
    description="AI-powered financial analytics chatbot",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(upload_router, prefix="/api", tags=["upload"])
app.include_router(chat_router, prefix="/api", tags=["chat"])

# Import and include local chat router (no API key needed)
try:
    from .chat_local import router as chat_local_router
    app.include_router(chat_local_router, prefix="/api", tags=["chat-local"])
except ImportError:
    pass  # Local chat not available

# Serve static files (frontend)
frontend_dir = Path(__file__).parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")

@app.get("/")
async def root():
    """Serve the frontend HTML."""
    frontend_file = frontend_dir / "simple_ui.html"
    if frontend_file.exists():
        return FileResponse(frontend_file)
    return {"message": "Business Operations AI API", "docs": "/docs"}

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "business-operations-ai"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)