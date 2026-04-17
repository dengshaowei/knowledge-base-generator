"""
Knowledge base generator service.
"""
import json
import hashlib
from pathlib import Path
from typing import Dict, List
from datetime import datetime
from collections import defaultdict

from app.services.parser import FileParser
from app.services.classifier import DocumentClassifier


class KnowledgeBaseGenerator:
    """Generate structured knowledge base from documents."""
    
    def __init__(self, output_dir: Path):
        self.output_dir = Path(output_dir)
        self.parser = FileParser()
        self.classifier = DocumentClassifier()
    
    def sanitize_filename(self, filename: str) -> str:
        """Sanitize filename for safe file system usage."""
        # Remove or replace unsafe characters
        filename = filename.replace('/', '_').replace('\\', '_')
        filename = filename.replace(':', '_').replace('*', '_')
        filename = filename.replace('?', '_').replace('"', '_')
        filename = filename.replace('<', '_').replace('>', '_')
        filename = filename.replace('|', '_')
        # Limit length
        if len(filename) > 100:
            filename = filename[:100]
        return filename or 'untitled'
    
    def generate_summary_md(self, organized_data: Dict, kb_name: str) -> str:
        """Generate SUMMARY.md with table of contents."""
        lines = [
            f"# {kb_name}",
            "",
            "## 目录",
            "",
            f"- 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"- 文档总数: {organized_data['total_count']}",
            "",
            "---",
            "",
        ]
        
        # Categories
        if organized_data['by_category']:
            lines.append("## 分类索引\n")
            for category, docs in sorted(organized_data['by_category'].items()):
                safe_cat = self.sanitize_filename(category)
                lines.append(f"- [{category}](categories/{safe_cat}.md) ({len(docs)} 篇)")
            lines.append("")
        
        # Timeline
        if organized_data['by_date']:
            lines.append("## 时间线\n")
            for date_key, docs in organized_data['by_date'].items():
                lines.append(f"- {date_key} ({len(docs)} 篇)")
            lines.append("")
        
        lines.append("---\n")
        
        # Document list
        lines.append("## 文档列表\n")
        lines.append("| 标题 | 分类 | 关键词 |")
        lines.append("|------|------|--------|")
        
        for doc in organized_data['documents']:
            keywords = ', '.join(doc['keywords'][:5])
            title = doc['title'][:50] + ('...' if len(doc['title']) > 50 else '')
            lines.append(f"| {title} | {doc['category']} | {keywords} |")
        
        return '\n'.join(lines)
    
    def generate_category_index(self, category: str, documents: List[Dict]) -> str:
        """Generate index file for a category."""
        lines = [
            f"# {category}",
            "",
            f"共 {len(documents)} 篇文档",
            "",
            "---",
            "",
            "## 文档列表\n",
        ]
        
        for i, doc in enumerate(documents, 1):
            doc_filename = self.sanitize_filename(doc['title']) + '.md'
            lines.append(f"{i}. [{doc['title']}]({doc_filename})")
            
            if doc['keywords']:
                keywords = ', '.join(doc['keywords'][:5])
                lines.append(f"   - 关键词: {keywords}")
            lines.append("")
        
        return '\n'.join(lines)
    
    def generate_document_md(self, original_doc: Dict, classified_doc: Dict) -> str:
        """Generate a single document markdown file."""
        lines = [
            f"# {classified_doc['title']}",
            "",
            f"**分类**: {classified_doc['category']}",
            "",
        ]
        
        if classified_doc['keywords']:
            lines.append(f"**关键词**: {', '.join(classified_doc['keywords'])}")
            lines.append("")
        
        if classified_doc.get('modified_time'):
            if isinstance(classified_doc['modified_time'], datetime):
                mod_time = classified_doc['modified_time'].strftime('%Y-%m-%d')
            else:
                mod_time = str(classified_doc['modified_time'])
            lines.append(f"**更新日期**: {mod_time}")
            lines.append("")
        
        lines.append("---")
        lines.append("")
        lines.append("## 原文内容")
        lines.append("")
        lines.append(original_doc['content'])
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append(f"*原始文件*: `{original_doc['original_path']}`")
        
        return '\n'.join(lines)
    
    def generate_search_index(self, organized_data: Dict) -> str:
        """Generate search index for client-side search."""
        search_index = {
            'documents': [],
            'categories': list(organized_data['by_category'].keys()),
            'generated_at': datetime.now().isoformat()
        }
        
        for doc in organized_data['documents']:
            search_index['documents'].append({
                'id': hashlib.md5(doc['original_path'].encode()).hexdigest()[:8],
                'title': doc['title'],
                'category': doc['category'],
                'keywords': doc['keywords'],
                'path': self.sanitize_filename(doc['title']) + '.md'
            })
        
        return json.dumps(search_index, ensure_ascii=False, indent=2)
    
    def generate_feishu_structure(self, organized_data: Dict) -> Dict:
        """
        Generate Feishu document structure.
        
        Returns a dictionary representing the folder/file structure
        that can be used with Feishu API to create documents.
        """
        structure = {
            'name': '知识库',
            'type': 'folder',
            'children': []
        }
        
        # Create category folders
        for category, docs in sorted(organized_data['by_category'].items()):
            folder = {
                'name': category,
                'type': 'folder',
                'children': [
                    {
                        'name': doc['title'],
                        'type': 'document',
                        'content': organized_data['documents'][
                            [d['original_path'] for d in organized_data['documents']].index(doc['original_path'])
                        ]['content'],
                        'metadata': {
                            'keywords': doc['keywords'],
                            'original_path': doc['original_path']
                        }
                    }
                    for doc in docs
                ]
            }
            structure['children'].append(folder)
        
        return structure
    
    def generate(self, source_path: Path, kb_name: str = None) -> Dict:
        """
        Generate knowledge base from source path.
        
        Args:
            source_path: Path to folder or archive file
            kb_name: Name for the knowledge base
            
        Returns:
            Dict with generation results and output paths
        """
        kb_name = kb_name or f"知识库_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Create output directory
        kb_dir = self.output_dir / kb_name
        kb_dir.mkdir(parents=True, exist_ok=True)
        
        # Parse documents
        if source_path.is_file() and source_path.suffix.lower() in ['.zip', '.tar', '.gz']:
            import zipfile
            temp_dir = self.output_dir / 'temp' / kb_name
            temp_dir.mkdir(parents=True, exist_ok=True)
            
            with zipfile.ZipFile(source_path, 'r') as zip_ref:
                zip_ref.extractall(temp_dir)
            
            parsed_docs = self.parser.parse_directory(temp_dir)
        else:
            parsed_docs = self.parser.parse_directory(source_path)
        
        if not parsed_docs:
            return {
                'success': False,
                'error': 'No supported documents found'
            }
        
        # Organize documents
        organized_data = self.classifier.organize_documents(parsed_docs)
        
        # Create output structure
        docs_dir = kb_dir / 'docs'
        docs_dir.mkdir(exist_ok=True)
        
        generated_files = []
        
        # Generate category indices
        categories_dir = kb_dir / 'categories'
        categories_dir.mkdir(exist_ok=True)
        
        for category, docs in organized_data['by_category'].items():
            cat_index = self.generate_category_index(category, docs)
            cat_filename = self.sanitize_filename(category) + '.md'
            (categories_dir / cat_filename).write_text(cat_index, encoding='utf-8')
            generated_files.append(f'categories/{cat_filename}')
        
        # Generate individual documents
        for i, (orig_doc, class_doc) in enumerate(zip(parsed_docs, organized_data['documents'])):
            doc_md = self.generate_document_md(orig_doc, class_doc)
            doc_filename = self.sanitize_filename(class_doc['title']) + '.md'
            (docs_dir / doc_filename).write_text(doc_md, encoding='utf-8')
            generated_files.append(f'docs/{doc_filename}')
        
        # Generate summary
        summary = self.generate_summary_md(organized_data, kb_name)
        (kb_dir / 'SUMMARY.md').write_text(summary, encoding='utf-8')
        generated_files.append('SUMMARY.md')
        
        # Generate search index
        search_index = self.generate_search_index(organized_data)
        (kb_dir / 'search_index.json').write_text(search_index, encoding='utf-8')
        generated_files.append('search_index.json')
        
        # Generate Feishu structure
        feishu_structure = self.generate_feishu_structure(organized_data)
        (kb_dir / 'feishu_structure.json').write_text(
            json.dumps(feishu_structure, ensure_ascii=False, indent=2),
            encoding='utf-8'
        )
        generated_files.append('feishu_structure.json')
        
        return {
            'success': True,
            'knowledge_base_name': kb_name,
            'output_path': str(kb_dir),
            'total_documents': len(parsed_docs),
            'categories': list(organized_data['by_category'].keys()),
            'generated_files': generated_files,
            'summary': summary,
            'feishu_structure': feishu_structure
        }
