from dataclasses import dataclass
from typing import Optional

@dataclass
class ChunkRecord:
    chunk_id: str
    author_id: str
    author_name: str
    book_id: str # for grouping and filter
    book_title: str
    version_id: str
    source_path: str
    chunk_index: int
    text: str # after cleaning and normalizing
    raw_text: str # before cleaning and normalizing
    section_title: Optional[str] = None # heading
    page_ref: Optional[str] = None # page number
    language_hint: Optional[str] = None 
    genre_hint: Optional[str] = None # poetry or prose or ...