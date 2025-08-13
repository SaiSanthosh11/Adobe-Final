"""
Main FastAPI application for PDF Insights Platform
Adobe Hackathon 2025 - From Brains to Experience
"""

from fastapi import FastAPI, HTTPException, Depends, UploadFile, File, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
import os
from pathlib import Path
import logging
from contextlib import asynccontextmanager

from config import settings
from database import database, engine, metadata
from models import documents, document_sections, query_history
from services.pdf_processor import PDFProcessor
from services.embedding_service import EmbeddingService
from services.llm_service import LLMService
from services.tts_service import TTSService
from routers import documents as documents_router
from routers import ai_features as ai_router
from routers import analytics as analytics_router

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Create uploads directory
UPLOAD_DIR = Path(settings.UPLOAD_DIR)
UPLOAD_DIR.mkdir(exist_ok=True)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("Starting PDF Insights Platform...")
    
    # Connect to database
    await database.connect()
    logger.info("Database connected")
    
    # Initialize services
    app.state.pdf_processor = PDFProcessor()
    app.state.embedding_service = EmbeddingService()
    app.state.llm_service = LLMService()
    app.state.tts_service = TTSService()
    
    logger.info("Services initialized")
    
    yield
    
    # Shutdown
    logger.info("Shutting down...")
    await database.disconnect()
    logger.info("Database disconnected")

# Create FastAPI app
app = FastAPI(
    title="PDF Insights Platform API",
    description="Intelligent PDF Reading & Insights Platform - Adobe Hackathon 2025",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(documents_router.router, prefix="/api", tags=["documents"])
app.include_router(ai_router.router, prefix="/api", tags=["ai-features"])
app.include_router(analytics_router.router, prefix="/api", tags=["analytics"])

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "services": {
            "database": "connected" if database.is_connected else "disconnected",
            "pdf_processor": "ready",
            "embedding_service": "ready",
            "llm_service": "ready",
            "tts_service": "ready"
        }
    }

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "PDF Insights Platform API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }

# Serve uploaded files
@app.get("/uploads/{file_path:path}")
async def serve_upload(file_path: str):
    """Serve uploaded files"""
    file_location = UPLOAD_DIR / file_path
    if not file_location.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(file_location)

# Error handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={"detail": "Not found"}
    )

@app.exception_handler(500)
async def internal_error_handler(request, exc):
    logger.error(f"Internal server error: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )
