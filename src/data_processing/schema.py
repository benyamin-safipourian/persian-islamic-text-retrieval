from dataclasses import dataclass
from typing import Optional

@dataclass
class ChunkRecord:
    text_uid: str
    chunk_id: str
    author_id: str
    author_name: str
    book_id: str # for grouping and filter
    book_title: str
    version_id: str
    source_path: str
    chunk_index: int
    text: str
    language_hint: Optional[str] = None 
    related_works: Optional[str] = None