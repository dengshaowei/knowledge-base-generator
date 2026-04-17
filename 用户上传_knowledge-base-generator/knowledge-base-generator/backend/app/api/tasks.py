"""
Task management API endpoints.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Any, Dict

from app.models import ProcessTask, TaskStatus, get_db
from app.utils.tasks import celery_app

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("/{task_id}")
async def get_task_status(task_id: str):
    """
    Get the status of a background task.
    
    Returns task progress, current step, and result if completed.
    """
    # Get Celery task result
    task_result = celery_app.AsyncResult(task_id)
    
    response = {
        "task_id": task_id,
        "status": task_result.state,
        "ready": task_result.ready(),
        "successful": task_result.successful() if task_result.ready() else None
    }
    
    # Get meta info if available
    if task_result.info:
        if isinstance(task_result.info, dict):
            response.update(task_result.info)
        else:
            response["info"] = str(task_result.info)
    
    # Get result if ready
    if task_result.ready():
        try:
            response["result"] = task_result.result
        except Exception as e:
            response["error"] = str(e)
    
    return response


@router.get("/{task_id}/progress")
async def get_task_progress(task_id: str):
    """Get detailed progress information for a task."""
    task_result = celery_app.AsyncResult(task_id)
    
    if task_result.state == 'PENDING':
        return {
            "task_id": task_id,
            "status": "pending",
            "progress": 0,
            "current_step": "Waiting in queue..."
        }
    
    if task_result.state == 'PROCESSING':
        meta = task_result.info or {}
        return {
            "task_id": task_id,
            "status": "processing",
            "progress": meta.get('progress', 0),
            "current_step": meta.get('current_step', 'Processing...')
        }
    
    if task_result.state == 'SUCCESS':
        result = task_result.result or {}
        return {
            "task_id": task_id,
            "status": "completed",
            "progress": 100,
            "current_step": "Completed",
            "result": result
        }
    
    if task_result.state == 'FAILURE':
        return {
            "task_id": task_id,
            "status": "failed",
            "progress": 0,
            "error": str(task_result.info)
        }
    
    return {
        "task_id": task_id,
        "status": task_result.state
    }


@router.delete("/{task_id}")
async def cancel_task(task_id: str):
    """Cancel a running task."""
    celery_app.control.revoke(task_id, terminate=True)
    
    # Update database
    db = next(get_db())
    try:
        task = db.query(ProcessTask).filter(ProcessTask.task_id == task_id).first()
        if task:
            task.status = TaskStatus.FAILED
            task.error_message = "Task cancelled by user"
            db.commit()
    finally:
        db.close()
    
    return {"task_id": task_id, "status": "cancelled"}


@router.get("/")
async def list_tasks(limit: int = 20, offset: int = 0):
    """List all tasks."""
    db = next(get_db())
    try:
        tasks = db.query(ProcessTask).order_by(
            ProcessTask.created_at.desc()
        ).offset(offset).limit(limit).all()
        
        return {
            "tasks": [
                {
                    "task_id": task.task_id,
                    "filename": task.filename,
                    "status": task.status.value if task.status else None,
                    "progress": task.progress,
                    "current_step": task.current_step,
                    "created_at": task.created_at.isoformat() if task.created_at else None,
                    "completed_at": task.completed_at.isoformat() if task.completed_at else None
                }
                for task in tasks
            ],
            "total": db.query(ProcessTask).count()
        }
    finally:
        db.close()
