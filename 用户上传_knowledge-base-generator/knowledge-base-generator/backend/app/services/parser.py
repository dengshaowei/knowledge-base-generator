"""
File parser service for extracting content from HTML, MD, and TXT files.
"""
import os
import chardet
from pathlib import Path
from typing import List, Dict, Tuple, Optional
from bs4 import BeautifulSoup
import html2text
from datetime import datetime


class FileParser:
    """Parse various file formats and extract content."""
    
    SUPPORTED_EXTENSIONS = {'.html', '.htm', '.md', '.txt', '.markdown'}
    
    def __init__(self):
        self.html_converter = html2text.HTML2Text()
        self.html_converter.ignore_links = False
        self.html_converter.ignore_images = False
        self.html_converter.body_width = 0  # No wrapping
    
    def detect_encoding(self, file_path: Path) -> str:
        """Detect file encoding."""
        with open(file_path, 'rb') as f:
            raw_data = f.read(10000)  # Read first 10KB
            result = chardet.detect(raw_data)
            return result['encoding'] or 'utf-8'
    
    def parse_file(self, file_path: Path) -> Optional[Dict]:
        """
        Parse a single file and return its content and metadata.
        
        Returns:
            Dict with keys: title, content, encoding, modified_time, extension
        """
        if not file_path.exists():
            return None
        
        ext = file_path.suffix.lower()
        if ext not in self.SUPPORTED_EXTENSIONS:
            return None
        
        try:
            if ext in ['.html', '.htm']:
                return self._parse_html(file_path)
            elif ext in ['.md', '.markdown']:
                return self._parse_markdown(file_path)
            else:
                return self._parse_text(file_path)
        except Exception as e:
            print(f"Error parsing {file_path}: {e}")
            return None
    
    def _parse_html(self, file_path: Path) -> Dict:
        """Parse HTML file and convert to Markdown."""
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            html_content = f.read()
        
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Extract title
        title_tag = soup.find('title')
        title = title_tag.get_text(strip=True) if title_tag else file_path.stem
        
        # Extract meta description as fallback title
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if not title and meta_desc:
            title = meta_desc.get('content', file_path.stem)
        
        # Convert to Markdown
        content = self.html_converter.handle(html_content)
        
        # Get metadata
        stat = file_path.stat()
        modified_time = datetime.fromtimestamp(stat.st_mtime)
        
        return {
            'title': title or file_path.stem,
            'content': content,
            'encoding': 'utf-8',
            'modified_time': modified_time,
            'extension': '.html',
            'original_path': str(file_path)
        }
    
    def _parse_markdown(self, file_path: Path) -> Dict:
        """Parse Markdown file."""
        encoding = self.detect_encoding(file_path)
        with open(file_path, 'r', encoding=encoding, errors='ignore') as f:
            content = f.read()
        
        # Extract title from first H1 or filename
        lines = content.split('\n')
        title = file_path.stem
        for line in lines:
            if line.startswith('# '):
                title = line[2:].strip()
                break
        
        stat = file_path.stat()
        modified_time = datetime.fromtimestamp(stat.st_mtime)
        
        return {
            'title': title,
            'content': content,
            'encoding': encoding,
            'modified_time': modified_time,
            'extension': '.md',
            'original_path': str(file_path)
        }
    
    def _parse_text(self, file_path: Path) -> Dict:
        """Parse plain text file."""
        encoding = self.detect_encoding(file_path)
        with open(file_path, 'r', encoding=encoding, errors='ignore') as f:
            content = f.read()
        
        # Use first line as title if it's short enough
        lines = content.split('\n')
        title = lines[0][:100] if lines else file_path.stem
        if len(title) > 50:
            title = file_path.stem
        
        stat = file_path.stat()
        modified_time = datetime.fromtimestamp(stat.st_mtime)
        
        return {
            'title': title,
            'content': content,
            'encoding': encoding,
            'modified_time': modified_time,
            'extension': '.txt',
            'original_path': str(file_path)
        }
    
    def parse_directory(self, directory: Path) -> List[Dict]:
        """
        Recursively parse all supported files in a directory.
        
        Returns:
            List of parsed file dictionaries
        """
        parsed_files = []
        
        for root, dirs, files in os.walk(directory):
            for filename in files:
                file_path = Path(root) / filename
                parsed = self.parse_file(file_path)
                if parsed:
                    parsed_files.append(parsed)
        
        return parsed_files
    
    def extract_from_archive(self, archive_path: Path, extract_to: Path) -> List[Dict]:
        """
        Extract files from archive (zip) and parse them.
        
        Returns:
            List of parsed file dictionaries
        """
        import zipfile
        
        extract_to.mkdir(parents=True, exist_ok=True)
        
        with zipfile.ZipFile(archive_path, 'r') as zip_ref:
            zip_ref.extractall(extract_to)
        
        return self.parse_directory(extract_to)
