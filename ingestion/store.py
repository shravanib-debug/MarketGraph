import sqlite3
import hashlib
import json
from typing import List, Dict, Any, Optional

class DocumentStore:
    def __init__(self, db_path: str = "marketgraph.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ticker TEXT NOT NULL,
                    source_type TEXT NOT NULL,
                    external_id TEXT,
                    title TEXT,
                    published_at TEXT,
                    content_hash TEXT UNIQUE NOT NULL,
                    raw_text TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS chunks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    document_id INTEGER NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    section_metadata TEXT,
                    text TEXT NOT NULL,
                    FOREIGN KEY (document_id) REFERENCES documents (id)
                )
            ''')
            
            # Indexes for fast lookups
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_doc_ticker ON documents(ticker)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_doc_external_id ON documents(external_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_chunk_doc_id ON chunks(document_id)')
            
            conn.commit()

    def _compute_hash(self, text: str) -> str:
        return hashlib.sha256(text.encode('utf-8')).hexdigest()

    def document_exists(self, external_id: str = None, content_hash: str = None) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            if content_hash:
                cursor.execute('SELECT 1 FROM documents WHERE content_hash = ?', (content_hash,))
                return cursor.fetchone() is not None
            if external_id:
                cursor.execute('SELECT 1 FROM documents WHERE external_id = ?', (external_id,))
                return cursor.fetchone() is not None
        return False

    def insert_document(self, ticker: str, source_type: str, raw_text: str, external_id: str = None, title: str = None, published_at: str = None) -> Optional[int]:
        content_hash = self._compute_hash(raw_text)
        
        if self.document_exists(content_hash=content_hash):
            return None # Already exists
            
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            try:
                cursor.execute('''
                    INSERT INTO documents (ticker, source_type, external_id, title, published_at, content_hash, raw_text)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (ticker, source_type, external_id, title, published_at, content_hash, raw_text))
                return cursor.lastrowid
            except sqlite3.IntegrityError:
                return None

    def insert_chunks(self, document_id: int, chunks: List[Dict[str, Any]]):
        """
        chunks: List of dicts with 'text', 'chunk_index', and 'section_metadata'
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # First, check if chunks for this document already exist to avoid duplicates if re-run
            cursor.execute('SELECT 1 FROM chunks WHERE document_id = ? LIMIT 1', (document_id,))
            if cursor.fetchone():
                return # Chunks already exist
                
            for chunk in chunks:
                cursor.execute('''
                    INSERT INTO chunks (document_id, chunk_index, section_metadata, text)
                    VALUES (?, ?, ?, ?)
                ''', (
                    document_id, 
                    chunk.get('chunk_index', 0), 
                    json.dumps(chunk.get('section_metadata', {})), 
                    chunk.get('text', '')
                ))
            conn.commit()
