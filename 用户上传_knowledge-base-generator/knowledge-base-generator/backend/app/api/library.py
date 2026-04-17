"""
Knowledge base library API endpoints.
"""
import os
import json
from pathlib import Path
from typing import List, Optional
from datetime import datetime

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from app.config import settings
from app.models import KnowledgeBase, Document, get_db

router = APIRouter(prefix="/library", tags=["library"])


class KnowledgeBaseResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    total_files: int
    total_docs: int
    categories: List[str]
    created_at: datetime


@router.get("/")
async def list_knowledge_bases():
    """List all knowledge bases."""
    db = next(get_db())
    try:
        kb_list = db.query(KnowledgeBase).order_by(
            KnowledgeBase.created_at.desc()
        ).all()
        
        return {
            "knowledge_bases": [
                {
                    "id": kb.id,
                    "name": kb.name,
                    "description": kb.description,
                    "base_path": kb.base_path,
                    "total_files": kb.total_files,
                    "total_docs": kb.total_docs,
                    "categories": json.loads(kb.categories) if kb.categories else [],
                    "created_at": kb.created_at.isoformat() if kb.created_at else None
                }
                for kb in kb_list
            ],
            "total": len(kb_list)
        }
    finally:
        db.close()


@router.get("/{kb_id}")
async def get_knowledge_base(kb_id: int):
    """Get details of a specific knowledge base."""
    db = next(get_db())
    try:
        kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
        
        if not kb:
            raise HTTPException(status_code=404, detail="Knowledge base not found")
        
        # Get documents
        docs = db.query(Document).filter(
            Document.knowledge_base_id == kb_id
        ).all()
        
        return {
            "id": kb.id,
            "name": kb.name,
            "description": kb.description,
            "base_path": kb.base_path,
            "total_files": kb.total_files,
            "total_docs": kb.total_docs,
            "categories": json.loads(kb.categories) if kb.categories else [],
            "documents": [
                {
                    "id": doc.id,
                    "title": doc.title,
                    "category": doc.category,
                    "tags": json.loads(doc.tags) if doc.tags else [],
                    "original_path": doc.original_path,
                    "markdown_path": doc.markdown_path
                }
                for doc in docs
            ],
            "created_at": kb.created_at.isoformat() if kb.created_at else None
        }
    finally:
        db.close()


@router.get("/{kb_id}/summary")
async def get_knowledge_base_summary(kb_id: int):
    """Get the SUMMARY.md of a knowledge base."""
    db = next(get_db())
    try:
        kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
        
        if not kb:
            raise HTTPException(status_code=404, detail="Knowledge base not found")
        
        summary_path = Path(kb.base_path) / "SUMMARY.md"
        if not summary_path.exists():
            raise HTTPException(status_code=404, detail="Summary not found")
        
        content = summary_path.read_text(encoding='utf-8')
        
        return {
            "kb_id": kb_id,
            "name": kb.name,
            "summary": content
        }
    finally:
        db.close()


@router.get("/{kb_id}/categories")
async def get_knowledge_base_categories(kb_id: int):
    """Get category list of a knowledge base."""
    db = next(get_db())
    try:
        kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
        
        if not kb:
            raise HTTPException(status_code=404, detail="Knowledge base not found")
        
        categories = json.loads(kb.categories) if kb.categories else []
        
        # Get document count per category
        category_counts = {}
        docs = db.query(Document).filter(
            Document.knowledge_base_id == kb_id
        ).all()
        
        for doc in docs:
            cat = doc.category or '其他'
            category_counts[cat] = category_counts.get(cat, 0) + 1
        
        return {
            "kb_id": kb_id,
            "categories": [
                {
                    "name": cat,
                    "count": category_counts.get(cat, 0)
                }
                for cat in categories
            ]
        }
    finally:
        db.close()


@router.get("/{kb_id}/documents/{doc_id}")
async def get_document(kb_id: int, doc_id: int):
    """Get a specific document content."""
    db = next(get_db())
    try:
        doc = db.query(Document).filter(
            Document.id == doc_id,
            Document.knowledge_base_id == kb_id
        ).first()
        
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        
        doc_path = Path(doc.markdown_path)
        if not doc_path.exists():
            raise HTTPException(status_code=404, detail="Document file not found")
        
        content = doc_path.read_text(encoding='utf-8')
        
        return {
            "id": doc.id,
            "title": doc.title,
            "category": doc.category,
            "keywords": json.loads(doc.keywords) if doc.keywords else [],
            "content": content
        }
    finally:
        db.close()


@router.get("/{kb_id}/search")
async def search_knowledge_base(kb_id: int, q: str):
    """Search within a knowledge base."""
    db = next(get_db())
    try:
        kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
        
        if not kb:
            raise HTTPException(status_code=404, detail="Knowledge base not found")
        
        # Search in documents
        docs = db.query(Document).filter(
            Document.knowledge_base_id == kb_id
        ).all()
        
        query_lower = q.lower()
        results = []
        
        for doc in docs:
            # Check title and keywords
            if query_lower in doc.title.lower():
                results.append({
                    "id": doc.id,
                    "title": doc.title,
                    "category": doc.category,
                    "match_type": "title"
                })
                continue
            
            keywords = json.loads(doc.keywords) if doc.keywords else []
            if any(query_lower in kw.lower() for kw in keywords):
                results.append({
                    "id": doc.id,
                    "title": doc.title,
                    "category": doc.category,
                    "match_type": "keyword"
                })
                continue
        
        return {
            "kb_id": kb_id,
            "query": q,
            "results": results,
            "total": len(results)
        }
    finally:
        db.close()


@router.get("/{kb_id}/search-index")
async def get_search_index(kb_id: int):
    """Get the search index for a knowledge base."""
    db = next(get_db())
    try:
        kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
        
        if not kb:
            raise HTTPException(status_code=404, detail="Knowledge base not found")
        
        index_path = Path(kb.base_path) / "search_index.json"
        if not index_path.exists():
            raise HTTPException(status_code=404, detail="Search index not found")
        
        return JSONResponse(content=json.loads(index_path.read_text(encoding='utf-8')))
    finally:
        db.close()


@router.get("/{kb_id}/feishu-structure")
async def get_feishu_structure(kb_id: int):
    """Get Feishu document structure."""
    db = next(get_db())
    try:
        kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
        
        if not kb:
            raise HTTPException(status_code=404, detail="Knowledge base not found")
        
        structure_path = Path(kb.base_path) / "feishu_structure.json"
        if not structure_path.exists():
            raise HTTPException(status_code=404, detail="Feishu structure not found")
        
        return JSONResponse(content=json.loads(structure_path.read_text(encoding='utf-8')))
    finally:
        db.close()


@router.delete("/{kb_id}")
async def delete_knowledge_base(kb_id: int):
    """Delete a knowledge base."""
    db = next(get_db())
    try:
        kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
        
        if not kb:
            raise HTTPException(status_code=404, detail="Knowledge base not found")
        
        # Delete files
        import shutil
        kb_path = Path(kb.base_path)
        if kb_path.exists():
            shutil.rmtree(kb_path)
        
        # Delete documents
        db.query(Document).filter(Document.knowledge_base_id == kb_id).delete()
        
        # Delete knowledge base record
        db.delete(kb)
        db.commit()
        
        return {"status": "deleted", "kb_id": kb_id}
    finally:
        db.close()


@router.get("/{kb_id}/download")
async def download_knowledge_base(kb_id: int):
    """Download knowledge base as a ZIP file."""
    db = next(get_db())
    try:
        kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
        
        if not kb:
            raise HTTPException(status_code=404, detail="Knowledge base not found")
        
        kb_path = Path(kb.base_path)
        if not kb_path.exists():
            raise HTTPException(status_code=404, detail="Knowledge base files not found")
        
        # Create zip file
        import tempfile
        import zipfile
        
        zip_filename = f"{kb.name}.zip"
        zip_path = Path(tempfile.gettempdir()) / zip_filename
        
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for file_path in kb_path.rglob('*'):
                if file_path.is_file():
                    arcname = file_path.relative_to(kb_path)
                    zipf.write(file_path, arcname)
        
        return FileResponse(
            zip_path,
            media_type='application/zip',
            filename=zip_filename
        )
    finally:
        db.close()
