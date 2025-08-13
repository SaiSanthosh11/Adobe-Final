"""
FastAPI backend for PDF Insights Platform
"""

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from typing import List, Optional
import uuid
import shutil
from pathlib import Path
import logging
from datetime import datetime
import json

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create uploads directory
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# Simple in-memory storage for demo
documents_db = {}
sections_db = {}

app = FastAPI(
    title="PDF Insights Platform API",
    description="FastAPI backend for Adobe Hackathon 2025",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "message": "FastAPI backend running",
        "adobe_api": "configured"
    }

@app.post("/api/upload")
async def upload_document(file: UploadFile = File(...)):
    """Upload and process a PDF document"""
    
    # Validate file type
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    # Validate file size (50MB limit)
    if file.size and file.size > 50 * 1024 * 1024:
        raise HTTPException(
            status_code=400, 
            detail="File size exceeds maximum limit of 50MB"
        )
    
    try:
        # Generate unique filename
        document_id = str(uuid.uuid4())
        file_extension = Path(file.filename).suffix
        filename = f"{document_id}{file_extension}"
        file_path = UPLOAD_DIR / filename
        
        # Save uploaded file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Create document record
        document_data = {
            "id": document_id,
            "filename": filename,
            "original_filename": file.filename,
            "file_path": str(file_path),
            "file_size": file_path.stat().st_size,
            "mime_type": file.content_type,
            "upload_date": datetime.utcnow().isoformat(),
            "processed": True,  # Mark as processed immediately for demo
            "processing_error": None,
            "metadata": {
                "title": file.filename,
                "page_count": 10,  # Mock data
                "sections_count": 5
            },
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }
        
        # Store in memory
        documents_db[document_id] = document_data
        
        # Create mock sections
        for i in range(5):
            section_id = str(uuid.uuid4())
            section_data = {
                "id": section_id,
                "document_id": document_id,
                "section_number": i + 1,
                "title": f"Section {i + 1}",
                "content": f"This is the content of section {i + 1} from {file.filename}. " * 10,
                "page_number": i + 1,
                "font_size": 12.0,
                "font_weight": "normal",
                "bbox": {
                    "x": 50,
                    "y": 100 + (i * 100),
                    "width": 500,
                    "height": 80
                },
                "created_at": datetime.utcnow().isoformat()
            }
            sections_db[section_id] = section_data
        
        logger.info(f"Document uploaded: {document_id}")
        
        return document_data
        
    except Exception as e:
        logger.error(f"Error uploading document: {e}")
        # Clean up file if it was created
        if 'file_path' in locals() and file_path.exists():
            file_path.unlink()
        raise HTTPException(status_code=500, detail="Failed to upload document")

@app.get("/api/documents")
async def list_documents():
    """List all documents"""
    return list(documents_db.values())

@app.get("/api/documents/{document_id}")
async def get_document(document_id: str):
    """Get a specific document"""
    if document_id not in documents_db:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return documents_db[document_id]

@app.get("/api/documents/{document_id}/download")
async def download_document(document_id: str):
    """Download the original PDF file"""
    if document_id not in documents_db:
        raise HTTPException(status_code=404, detail="Document not found")
    
    document = documents_db[document_id]
    file_path = Path(document["file_path"])
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk")
    
    return FileResponse(
        path=file_path,
        filename=document["original_filename"],
        media_type="application/pdf"
    )

@app.get("/api/documents/{document_id}/sections")
async def get_document_sections(document_id: str):
    """Get all sections for a document"""
    if document_id not in documents_db:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Get sections for this document
    document_sections = [
        section for section in sections_db.values()
        if section["document_id"] == document_id
    ]
    
    return sorted(document_sections, key=lambda x: x["section_number"])

@app.post("/api/related-sections")
async def get_related_sections(request: dict):
    """Get related sections (mock implementation)"""
    document_id = request.get("document_id")
    section_id = request.get("section_id")
    max_results = request.get("max_results", 5)
    
    # Mock related sections
    related_sections = []
    
    # Get some random sections from other documents
    other_sections = [
        section for section in sections_db.values()
        if section["document_id"] != document_id
    ][:max_results]
    
    for section in other_sections:
        document = documents_db.get(section["document_id"])
        if document:
            related_sections.append({
                "section": section,
                "similarity_score": 0.85,  # Mock score
                "snippet": section["content"][:150] + "...",
                "document": document
            })
    
    return {
        "related_sections": related_sections,
        "total_found": len(related_sections),
        "processing_time": 0.5,
        "query_text": "Mock query"
    }

@app.post("/api/insights")
async def generate_insights(request: dict):
    """Generate AI insights (mock implementation)"""
    section_id = request.get("section_id")
    
    if section_id not in sections_db:
        raise HTTPException(status_code=404, detail="Section not found")
    
    # Mock insights
    insights = [
        {
            "type": "key_insight",
            "content": "This section discusses important concepts related to the document's main theme.",
            "confidence_score": 0.9
        },
        {
            "type": "did_you_know",
            "content": "Did you know? This type of content is commonly found in technical documentation.",
            "confidence_score": 0.8
        }
    ]
    
    return {
        "insights": insights,
        "processing_time": 1.2,
        "section_id": section_id
    }

@app.delete("/api/documents/{document_id}")
async def delete_document(document_id: str):
    """Delete a document and its sections"""
    if document_id not in documents_db:
        raise HTTPException(status_code=404, detail="Document not found")
    
    try:
        # Delete file
        document = documents_db[document_id]
        file_path = Path(document["file_path"])
        if file_path.exists():
            file_path.unlink()
        
        # Delete sections
        sections_to_delete = [
            section_id for section_id, section in sections_db.items()
            if section["document_id"] == document_id
        ]
        for section_id in sections_to_delete:
            del sections_db[section_id]
        
        # Delete document
        del documents_db[document_id]
        
        logger.info(f"Deleted document {document_id}")
        
        return {"message": "Document deleted successfully"}
        
    except Exception as e:
        logger.error(f"Error deleting document {document_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete document")

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "PDF Insights Platform API - FastAPI Version",
        "version": "1.0.0",
        "adobe_client_id": "c5a0510665e747e49b42cb9daa8b5902",
        "docs": "/docs",
        "health": "/health"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
