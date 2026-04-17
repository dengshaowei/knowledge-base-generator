"""
Intelligent classifier service for organizing documents.
"""
import re
from pathlib import Path
from typing import List, Dict, Set, Tuple
from collections import defaultdict
from datetime import datetime
from dataclasses import dataclass


@dataclass
class Category:
    """Represents a document category."""
    name: str
    keywords: Set[str]
    priority: int = 0


class DocumentClassifier:
    """Classify and categorize documents based on content and metadata."""
    
    # Default category patterns
    DEFAULT_CATEGORIES = {
        '技术文档': {
            'keywords': {'api', 'sdk', '代码', '开发', 'programming', 'code', '开发', '技术', 
                        'function', 'class', 'module', 'documentation', 'guide', 'tutorial',
                        'install', '配置', 'config', 'setup', '部署', 'deploy'},
            'priority': 10
        },
        '用户指南': {
            'keywords': {'user', 'guide', 'manual', '使用', '教程', '入门', 'getting started',
                        'how to', 'quick start', 'beginner', ' introduction', '介绍'},
            'priority': 8
        },
        'API文档': {
            'keywords': {'api', 'endpoint', 'request', 'response', 'json', 'xml', 'rest',
                        'graphql', 'grpc', 'swagger', 'openapi', '接口'},
            'priority': 9
        },
        '配置参考': {
            'keywords': {'config', 'configuration', 'settings', 'options', '参数', '配置',
                        'environment', 'env', 'yaml', 'json', 'toml', 'ini'},
            'priority': 7
        },
        '常见问题': {
            'keywords': {'faq', 'question', 'answer', '问题', '解答', 'troubleshoot',
                        'error', 'issue', 'problem', 'solution', 'fix'},
            'priority': 6
        },
        '发布说明': {
            'keywords': {'changelog', 'release', 'version', 'history', '更新', '版本',
                        'release notes', 'news', 'announcement'},
            'priority': 5
        },
        '架构设计': {
            'keywords': {'architecture', 'design', 'diagram', 'flow', 'structure', '架构',
                        '设计', '示意图', '流程图', '组件', 'module'},
            'priority': 8
        },
        '其他文档': {
            'keywords': set(),
            'priority': 0
        }
    }
    
    def __init__(self):
        self.categories = {
            name: Category(name, set(data['keywords']), data['priority'])
            for name, data in self.DEFAULT_CATEGORIES.items()
        }
    
    def extract_keywords(self, text: str, max_keywords: int = 10) -> List[str]:
        """Extract keywords from text content."""
        # Remove markdown syntax
        text = re.sub(r'[#*`\[\](){}<>]', ' ', text)
        text = re.sub(r'https?://\S+', '', text)
        
        # Split into words
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
        
        # Filter out common English stop words
        stop_words = {
            'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'had',
            'her', 'was', 'one', 'our', 'out', 'has', 'have', 'been', 'were',
            'being', 'this', 'that', 'with', 'from', 'they', 'will', 'would',
            'there', 'their', 'what', 'about', 'which', 'when', 'make', 'like',
            'just', 'over', 'such', 'into', 'than', 'them', 'could', 'other',
            'then', 'also', 'more', 'any', 'some', 'these', 'those', 'each'
        }
        
        words = [w for w in words if w not in stop_words]
        
        # Count word frequency
        word_freq = defaultdict(int)
        for word in words:
            word_freq[word] += 1
        
        # Return top keywords
        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return [word for word, _ in sorted_words[:max_keywords]]
    
    def extract_chinese_keywords(self, text: str, max_keywords: int = 10) -> List[str]:
        """Extract Chinese keywords from text."""
        # Extract Chinese phrases (2-4 characters)
        chinese_pattern = re.compile(r'[\u4e00-\u9fff]{2,4}')
        phrases = chinese_pattern.findall(text)
        
        # Filter out common phrases
        stop_phrases = {'的', '是', '在', '了', '和', '与', '或', '以及', '对于', '关于'}
        phrases = [p for p in phrases if p not in stop_phrases]
        
        # Count frequency
        phrase_freq = defaultdict(int)
        for phrase in phrases:
            phrase_freq[phrase] += 1
        
        sorted_phrases = sorted(phrase_freq.items(), key=lambda x: x[1], reverse=True)
        return [phrase for phrase, _ in sorted_phrases[:max_keywords]]
    
    def classify_by_filename(self, filename: str) -> str:
        """Classify document based on filename."""
        filename_lower = filename.lower()
        
        for category_name, category in self.categories.items():
            if any(kw in filename_lower for kw in category.keywords):
                return category_name
        
        return '其他文档'
    
    def classify_by_content(self, content: str, title: str) -> str:
        """Classify document based on content and title."""
        combined_text = f"{title} {content}".lower()
        
        best_match = '其他文档'
        best_score = 0
        
        for category_name, category in self.categories.items():
            score = sum(1 for kw in category.keywords if kw in combined_text)
            # Boost score for title matches
            if any(kw in title.lower() for kw in category.keywords):
                score += 5
            score *= category.priority
            
            if score > best_score:
                best_score = score
                best_match = category_name
        
        return best_match
    
    def classify_document(self, parsed_doc: Dict) -> Dict:
        """Classify a parsed document."""
        title = parsed_doc.get('title', '')
        content = parsed_doc.get('content', '')
        original_path = parsed_doc.get('original_path', '')
        
        # Classify
        category = self.classify_by_content(content, title)
        if category == '其他文档':
            category = self.classify_by_filename(Path(original_path).name)
        
        # Extract keywords
        english_keywords = self.extract_keywords(content)
        chinese_keywords = self.extract_chinese_keywords(content)
        keywords = english_keywords + chinese_keywords
        
        return {
            'title': title,
            'category': category,
            'keywords': keywords[:15],  # Limit to 15 keywords
            'original_path': original_path,
            'modified_time': parsed_doc.get('modified_time')
        }
    
    def group_by_date(self, documents: List[Dict]) -> Dict[str, List[Dict]]:
        """Group documents by modification date."""
        groups = defaultdict(list)
        
        for doc in documents:
            modified_time = doc.get('modified_time')
            if modified_time:
                if isinstance(modified_time, str):
                    try:
                        modified_time = datetime.fromisoformat(modified_time)
                    except:
                        continue
                
                # Group by year-month
                date_key = modified_time.strftime('%Y-%m')
                groups[date_key].append(doc)
        
        return dict(sorted(groups.items(), reverse=True))
    
    def organize_documents(self, parsed_documents: List[Dict]) -> Dict:
        """
        Organize documents into a structured knowledge base.
        
        Returns:
            Dict with categories, timeline, and document metadata
        """
        classified_docs = [self.classify_document(doc) for doc in parsed_documents]
        
        # Group by category
        by_category = defaultdict(list)
        for doc in classified_docs:
            by_category[doc['category']].append(doc)
        
        # Group by date
        by_date = self.group_by_date(classified_docs)
        
        return {
            'documents': classified_docs,
            'by_category': dict(by_category),
            'by_date': by_date,
            'total_count': len(classified_docs)
        }
