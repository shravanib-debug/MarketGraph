import re
from typing import List, Dict, Any

class Chunker:
    def __init__(self, max_chunk_size: int = 1500, overlap: int = 200):
        self.max_chunk_size = max_chunk_size
        self.overlap = overlap
        
    def chunk_document(self, text: str, source_type: str = "") -> List[Dict[str, Any]]:
        """
        Splits text into chunks, preserving some contextual boundaries like paragraphs.
        In a production GraphRAG system, this would use semantic chunking or 
        more aware structural chunking (e.g. keeping SEC 10-K sections together).
        """
        # Split by double newline to get rough paragraphs
        paragraphs = re.split(r'\n\s*\n', text)
        
        chunks = []
        current_chunk_text = ""
        chunk_index = 0
        
        # A simple rolling window over paragraphs
        for p in paragraphs:
            p = p.strip()
            if not p:
                continue
                
            # If a single paragraph is too large, we split it by chunks
            if len(current_chunk_text) + len(p) + 2 > self.max_chunk_size and current_chunk_text:
                chunks.append({
                    "chunk_index": chunk_index,
                    "text": current_chunk_text,
                    "section_metadata": {"source_type": source_type}
                })
                chunk_index += 1
                
                # Start new chunk
                current_chunk_text = p
            else:
                if current_chunk_text:
                    current_chunk_text += "\n\n" + p
                else:
                    current_chunk_text = p
            
            # If current_chunk_text itself is larger than max_chunk_size (e.g., massive paragraph)
            while len(current_chunk_text) > self.max_chunk_size:
                chunks.append({
                    "chunk_index": chunk_index,
                    "text": current_chunk_text[:self.max_chunk_size],
                    "section_metadata": {"source_type": source_type}
                })
                chunk_index += 1
                current_chunk_text = current_chunk_text[self.max_chunk_size - self.overlap:]
                    
        # Add the last chunk
        if current_chunk_text:
            chunks.append({
                "chunk_index": chunk_index,
                "text": current_chunk_text,
                "section_metadata": {"source_type": source_type}
            })
            
        return chunks
