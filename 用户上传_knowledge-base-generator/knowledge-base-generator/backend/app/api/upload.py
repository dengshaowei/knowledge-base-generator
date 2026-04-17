"""
File upload API endpoints.
"""
import os
import json
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.config import settings
from app.models import UploadSession, get_db
from app.utils.file_handler import FileHandler
from app.utils.tasks import process_knowledge_base

router = APIRouter(prefix="/upload", tags=["upload"])
file_handler = FileHandler()


class InitUploadRequest(BaseModel):
    filename: str
    file_size: int
    total_chunks: int


class ChunkUploadRequest(BaseModel):
    session_id: str
    chunk_index: int


class CompleteUploadRequest(BaseModel):
    session_id: str
    kb_name: Optional[str] = None


@router.post("/init")
async def init_upload(request: InitUploadRequest):
    """
    Initialize a new upload session.
    
    Validates file size and generates session ID.
    """
    # Check file size
    if request.file_size > settings.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size is {settings.MAX_FILE_SIZE / (1024**3):.1f} GB"
        )
    
    # Check file type
    if not file_handler.is_supported_file(request.filename):
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Supported: HTML, MD, TXT, ZIP, TAR, GZ"
        )
    
    # Generate session ID
    session_id = file_handler.generate_session_id()
    
    # Create database session record
    db = next(get_db())
    try:
        upload_session = UploadSession(
            session_id=session_id,
            filename=request.filename,
            file_size=request.file_size,
            chunk_count=request.total_chunks,
            uploaded_chunks="[]",
            status="initializing"
        )
        db.add(upload_session)
        db.commit()
    finally:
        db.close()
    
    return {
        "session_id": session_id,
        "chunk_size": settings.CHUNK_SIZE,
        "status": "initialized"
    }


@router.post("/chunk")
async def upload_chunk(
    session_id: str = Form(...),
    chunk_index: int = Form(...),
    chunk: UploadFile = File(...)
):
    """
    Upload a single chunk of the file.
    
    Supports resumable uploads by tracking which chunks have been received.
    """
    # Read chunk content
    content = await chunk.read()
    
    # Save chunk
    success = file_handler.save_chunk(session_id, chunk_index, content)
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to save chunk")
    
    # Update database
    db = next(get_db())
    try:
        upload_session = db.query(UploadSession).filter(
            UploadSession.session_id == session_id
        ).first()
        
        if not upload_session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Update uploaded chunks
        uploaded = json.loads(upload_session.uploaded_chunks)
        if chunk_index not in uploaded:
            uploaded.append(chunk_index)
            upload_session.uploaded_chunks = json.dumps(uploaded)
        
        upload_session.status = "uploading"
        db.commit()
        
        return {
            "session_id": session_id,
            "chunk_index": chunk_index,
            "uploaded_chunks": len(uploaded),
            "total_chunks": upload_session.chunk_count,
            "status": "success"
        }
    finally:
        db.close()


@router.post("/complete")
async def complete_upload(request: CompleteUploadRequest):
    """
    Complete the upload by assembling all chunks.
    
    Optionally starts background processing task.
    """
    db = next(get_db())
    try:
        upload_session = db.query(UploadSession).filter(
            UploadSession.session_id == request.session_id
        ).first()
        
        if not upload_session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Check if all chunks are uploaded
        uploaded = json.loads(upload_session.uploaded_chunks)
        if len(uploaded) < upload_session.chunk_count:
            raise HTTPException(
                status_code=400,
                detail=f"Not all chunks uploaded. {len(uploaded)}/{upload_session.chunk_count}"
            )
        
        # Assemble chunks
        success, file_path = file_handler.assemble_chunks(
            request.session_id,
            upload_session.chunk_count,
            upload_session.filename
        )
        
        if not success:
            upload_session.status = "failed"
            db.commit()
            raise HTTPException(status_code=500, detail="Failed to assemble file")
        
        # Update session
        upload_session.status = "assembled"
        upload_session.file_path = str(file_path)
        db.commit()
        
        return {
            "session_id": request.session_id,
            "filename": upload_session.filename,
            "file_path": str(file_path),
            "file_size": upload_session.file_size,
            "status": "assembled"
        }
    finally:
        db.close()


@router.post("/process")
async def start_processing(
    session_id: str = Form(...),
    kb_name: Optional[str] = Form(None)
):
    """
    Start background processing of the uploaded file.
    """
    db = next(get_db())
    try:
        upload_session = db.query(UploadSession).filter(
            UploadSession.session_id == session_id
        ).first()
        
        if not upload_session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        if upload_session.status != "assembled":
            raise HTTPException(
                status_code=400,
                detail=f"File not ready for processing. Status: {upload_session.status}"
            )
        
        # Start Celery task
        task = process_knowledge_base.delay(
            session_id,
            upload_session.file_path,
            kb_name
        )
        
        return {
            "task_id": task.id,
            "session_id": session_id,
            "status": "processing"
        }
    finally:
        db.close()


@router.get("/status/{session_id}")
async def get_upload_status(session_id: str):
    """Get the status of an upload session."""
    db = next(get_db())
    try:
        upload_session = db.query(UploadSession).filter(
            UploadSession.session_id == session_id
        ).first()
        
        if not upload_session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        uploaded = json.loads(upload_session.uploaded_chunks)
        
        return {
            "session_id": session_id,
            "filename": upload_session.filename,
            "file_size": upload_session.file_size,
            "total_chunks": upload_session.chunk_count,
            "uploaded_chunks": len(uploaded),
            "progress": len(uploaded) / upload_session.chunk_count * 100 if upload_session.chunk_count > 0 else 0,
            "status": upload_session.status
        }
    finally:
        db.close()
