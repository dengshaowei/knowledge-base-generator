from app.api.upload import router as upload_router
from app.api.tasks import router as tasks_router
from app.api.library import router as library_router

__all__ = [
    'upload_router',
    'tasks_router',
    'library_router'
]
