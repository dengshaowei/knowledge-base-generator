"""
File handling utilities.
"""
import os
import hashlib
import uuid
from pathlib import Path
from typing import Tuple, Optional
import zipfile
import tarfile

from app.config import settings


class FileHandler:
    """Handle file operations for uploads and storage."""
    
    def __init__(self):
        self.upload_dir = settings.UPLOAD_DIR
        self.temp_dir = settings.TEMP_DIR
        self.chunk_dir = self.temp_dir / 'chunks'
        self.chunk_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_session_id(self) -> str:
        """Generate a unique session ID for upload."""
        return uuid.uuid4().hex
    
    def get_chunk_path(self, session_id: str, chunk_index: int) -> Path:
        """Get path for a specific chunk."""
        return self.chunk_dir / f"{session_id}_chunk_{chunk_index}"
    
    def save_chunk(self, session_id: str, chunk_index: int, content: bytes) -> bool:
        """Save an uploaded chunk."""
        try:
            chunk_path = self.get_chunk_path(session_id, chunk_index)
            with open(chunk_path, 'wb') as f:
                f.write(content)
            return True
        except Exception as e:
            print(f"Error saving chunk: {e}")
            return False
    
    def assemble_chunks(self, session_id: str, total_chunks: int, filename: str) -> Tuple[bool, Optional[Path]]:
        """
        Assemble uploaded chunks into a single file.
        
        Returns:
            Tuple of (success, file_path)
        """
        try:
            # Create uploads directory for this session
            session_dir = self.upload_dir / session_id
            session_dir.mkdir(parents=True, exist_ok=True)
            
            # Determine file type and create output path
            file_ext = Path(filename).suffix.lower()
            output_path = session_dir / filename
            
            # Handle archives
            if file_ext in ['.zip', '.tar', '.gz', '.tgz']:
                # For archives, assemble directly
                with open(output_path, 'wb') as outfile:
                    for i in range(total_chunks):
                        chunk_path = self.get_chunk_path(session_id, i)
                        if chunk_path.exists():
                            with open(chunk_path, 'rb') as infile:
                                outfile.write(infile.read())
            else:
                # For other files, just use the chunks as-is
                with open(output_path, 'wb') as outfile:
                    for i in range(total_chunks):
                        chunk_path = self.get_chunk_path(session_id, i)
                        if chunk_path.exists():
                            with open(chunk_path, 'rb') as infile:
                                outfile.write(infile.read())
            
            # Clean up chunks
            self.cleanup_chunks(session_id)
            
            return True, output_path
        
        except Exception as e:
            print(f"Error assembling chunks: {e}")
            return False, None
    
    def cleanup_chunks(self, session_id: str):
        """Remove chunk files after assembly."""
        try:
            for chunk_file in self.chunk_dir.glob(f"{session_id}_chunk_*"):
                chunk_file.unlink()
        except Exception as e:
            print(f"Error cleaning up chunks: {e}")
    
    def delete_upload(self, session_id: str):
        """Delete an uploaded file and its directory."""
        try:
            session_dir = self.upload_dir / session_id
            if session_dir.exists():
                shutil.rmtree(session_dir)
            return True
        except Exception as e:
            print(f"Error deleting upload: {e}")
            return False
    
    def calculate_file_hash(self, file_path: Path) -> str:
        """Calculate SHA256 hash of a file."""
        sha256_hash = hashlib.sha256()
        with open(file_path, 'rb') as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    
    def get_file_size(self, file_path: Path) -> int:
        """Get file size in bytes."""
        return file_path.stat().st_size
    
    def is_supported_file(self, filename: str) -> bool:
        """Check if file type is supported."""
        ext = Path(filename).suffix.lower()
        supported_extensions = {
            '.html', '.htm', '.md', '.markdown', '.txt',
            '.zip', '.tar', '.gz', '.tgz'
        }
        return ext in supported_extensions


# Import shutil for directory removal
import shutil
