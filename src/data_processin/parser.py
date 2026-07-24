from typing import List
from pathlib import Path
from .schema import ChunkRecord

class OpenITIParser:
    def __init__(self , raw_data_dir: str , output_dir: str):
        self.raw_data_dir = Path(raw_data_dir)
        self.output_dir = Path(output_dir)

    def discover_text_files(self) -> List[Path] :
        return []

    def load_meta_data(self , text_file: Path) -> dict:
        return {}

    def extract_raw_text(self , text_file: Path) -> str:
        return ""

    def clean_text(self , raw_text: str) -> str:
        return raw_text
    
    def normalize_text(self, text: str) -> str:
        return text

    def chunk_text(self , text: str) -> List[str]:
        return [text] if text else []
    
    def build_records(self , text_file: Path) -> List[ChunkRecord]:
        return []

    def save_records(self, records: list[ChunkRecord]) -> None:
        pass
    
    def run(self) -> List[ChunkRecord]:
        return []
        