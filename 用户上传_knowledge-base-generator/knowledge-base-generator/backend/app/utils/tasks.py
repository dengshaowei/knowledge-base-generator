"""
Celery tasks for background processing.
"""
import os
from celery import Celery
from pathlib import Path
import shutil

from app.config import settings
from app.services.generator import KnowledgeBaseGenerator

# Create Celery app
celery_app = Celery(
    'knowledge_base_tasks',
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND
)

# Celery configuration
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 1 hour max
    task_soft_time_limit=3300,  # 55 minutes soft limit
)


@celery_app.task(bind=True, name='process_knowledge_base')
def process_knowledge_base(self, upload_session_id: str, file_path: str, kb_name: str = None):
    """
    Background task to process uploaded files and generate knowledge base.
    
    Args:
        upload_session_id: ID of the upload session
        file_path: Path to the uploaded file
        kb_name: Optional name for the knowledge base
        
    Returns:
        Dict with processing results
    """
    task_id = self.request.id
    
    try:
        # Update task state
        self.update_state(
            state='PROCESSING',
            meta={'current_step': 'Parsing files', 'progress': 10}
        )
        
        source_path = Path(file_path)
        if not source_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Initialize generator
        generator = KnowledgeBaseGenerator(settings.OUTPUT_DIR)
        
        # Generate knowledge base
        self.update_state(
            state='PROCESSING',
            meta={'current_step': 'Generating knowledge base', 'progress': 30}
        )
        
        result = generator.generate(source_path, kb_name)
        
        self.update_state(
            state='PROCESSING',
            meta={'current_step': 'Finalizing', 'progress': 90}
        )
        
        return {
            'task_id': task_id,
            'status': 'completed',
            'progress': 100,
            'result': result
        }
        
    except Exception as e:
        return {
            'task_id': task_id,
            'status': 'failed',
            'error': str(e)
        }


@celery_app.task(name='cleanup_temp_files')
def cleanup_temp_files(directory: str):
    """Clean up temporary files after processing."""
    try:
        temp_path = Path(directory)
        if temp_path.exists():
            shutil.rmtree(temp_path)
        return {'cleaned': True, 'path': directory}
    except Exception as e:
        return {'cleaned': False, 'error': str(e)}
