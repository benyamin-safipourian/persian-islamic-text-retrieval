from typing import List
from pathlib import Path
from .schema import ChunkRecord
import json
from dataclasses import asdict
import re
import yaml
import string
from hazm import Normalizer
from camel_tools.utils.normalize import normalize_alef_ar, normalize_alef_maksura_ar



hazm_normalizer = Normalizer()


PLACEHOLDER_MARKERS = {
    "fulān", "permalink", "src@", "kitāb al-muʾallif",
    "risālaŧ al-muʾallif", "NODATA", "nodata", "NA", "n/a",
    "تاريخ", "مصدر", "unkown", "unknown",
    }

POETRY_WORKS = {
    "Diwan",
    "Mathnawi",
}

PROSE_WORKS = {
    "Masalik",
    "MajalisSabica",
    "AkhlaqMuhtashami",
}

def extract_work_name(stem: str) -> str:
    parts = stem.split(".")
    return parts[1] if len(parts) > 1 else ""

def get_strategy(stem: str) -> str:
    work = extract_work_name(stem)
    if work == "Diwan":
        return "Diwan"

    if work == "Mathnawi":
        return "Mathnawi"

    if work in PROSE_WORKS:
        return "prose"
    raise ValueError(f"Unknown work type for classification: {work} (stem={stem})")



class OpenITIParser:
    def __init__(self , raw_data_dir: str , output_dir: str):
        self.raw_data_dir = Path(raw_data_dir)
        self.output_dir = Path(output_dir)



    def discover_text_files(self) -> List[Path]:
        text_files = []

        for path in self.raw_data_dir.rglob("*"):
            if not path.is_file():
                continue

            if path.suffix.lower() in {".yml", ".md"}:
                continue

            text_files.append(path)

        return sorted(text_files)




    def _is_placeholder(self, value: str) -> bool:
        v = value.strip()
        if not v or v in {".", "-", "–", "—"}:
            return True
        return any(marker.lower() in v.lower() for marker in PLACEHOLDER_MARKERS)



    def _parse_yml(self, yml_path: Path) -> dict:
        if not yml_path.exists():
            return {}
        try:
            raw = yaml.safe_load(yml_path.read_text(encoding="utf-8")) or {}
        except Exception:
            return {}
        return {
            k: v for k, v in raw.items()
            if isinstance(v, str) and not self._is_placeholder(v)
        }




    def load_meta_data(self, text_file: Path) -> dict:
        # 0672JalalDinRumi.Diwan.Shamela0023734-ara1
        # author_id = 0672JalalDinRumi
        # book_id   = 0672JalalDinRumi.Diwan
        # version_id = stem 
        stem = text_file.stem  
        parts = stem.split(".")
        author_id = parts[0] if parts else stem
        author_name = author_id.lstrip(string.digits)
        book_id = ".".join(parts[:2]) if len(parts) >= 2 else stem

        base = text_file.parent

        author_yml = base / f"{author_id}.yml"
        book_yml   = base / f"{book_id}.yml"
        version_yml = base / f"{stem}.yml"


        meta = {}
        meta.update(self._parse_yml(author_yml))
        meta.update(self._parse_yml(book_yml))
        meta.update(self._parse_yml(version_yml))

        # normalize 
        return {
            "author_id":     author_id,
            "book_id":       book_id,
            "version_id":    stem,
            "author_name":   author_name,
            "book_title":    meta.get("title_ar") or meta.get("title") or stem,
            "language_hint": meta.get("language") or meta.get("lang"),
            "related":       meta.get("RELATED") or meta.get("related"),
            **{k: v for k, v in meta.items()
            if k not in {"author_name_ar","author_name","title_ar","title","language","lang","RELATED","related"}},
        }



    def extract_raw_text(self , text_file: Path) -> str:
        try:
            return text_file.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return text_file.read_text(encoding="utf-8", errors="replace")



    def clean_text_poetry(self , raw_text: str) -> str:
        #Remove OpenITI metadata header block, return only the body text.
        text = re.sub(
            r'^.*?#META#Header#End#\s*',
            '',
            raw_text,
            count=1,
            flags=re.DOTALL
        )
        #Strip ~~ from PageV tags
        text = re.sub(r'~~(PageV\d+P\d+)', r'\1', text)
        #Join only when ~~ is followed by Persian/Arabic char (actual line-wrap)
        text = re.sub(r'\n~~(?=[\u0600-\u06FF])', ' ', text)
        #Remove remaining standalone ~~ lines
        text = re.sub(r'\n?~~\n?', '\n', text)
        #Remove ms noise markers
        text = re.sub(r'\bms\d+\b', '', text)

        return text.strip()


    def clean_text_prose(self , text: str) -> str:
        text = re.sub(
            r'^.*?#META#Header#End#\s*',
            '',
            text,
            count=1,
            flags=re.DOTALL
        )
        text = re.sub(r'!\[image filename\]\(\./[^)]+\.png\)', '', text)
        #Remove section/paragraph markers (must run while line boundaries are intact)
        text = re.sub(r'^#{1,3}\s*\|?\s*', '', text, flags=re.MULTILINE)
        #Strip ~~ from PageV tags (keep metadata)
        text = re.sub(r'~~(PageV\d+P\d+)', r'\1', text)
        #Join ALL ~~ continuations with space
        text = re.sub(r'\n~~', ' ', text)
        #Remove ms noise markers
        text = re.sub(r'\bms\d+\b', '', text)

        return text.strip()



    def normalize_text(self, text: str) -> str:
        text = normalize_alef_ar(text)
        text = normalize_alef_maksura_ar(text)

        text = hazm_normalizer.normalize(text)
        return text





    def chunk_by_genre(self, text: str) -> List[str]:
        # Split cleaned poetry text into chunks by genre block
        blocks = re.split(r'(?=### \|\|)', text)
        return [b.strip() for b in blocks if b.strip()]

    def chunk_by_line_window(self, text: str, window: int = 15, overlap: int = 3) -> List[str]:
        # Split masnavi text into overlapping windows of verse lines
        lines = [l for l in text.splitlines() if re.match(r'^#\s*\d+', l)]
        chunks = []
        step = window - overlap
        for i in range(0, len(lines), step):
            chunk = lines[i:i + window]
            if chunk:
                chunks.append('\n'.join(chunk))
        return chunks



    def chunk_prose(self, text: str, pages_per_chunk: int = 3, overlap: int = 1) -> List[tuple]:
        # Split prose text into overlapping chunks of pages.
        # تقسیم متن بر اساس الگوهای صفحه و نگه‌داشتن خود تگ‌ها
        parts = re.split(r'(PageV\d+P\d+)', text)

        
        pages = []
        # Extract pages and filter out empty or very short pages
        for i in range(1, len(parts) - 1, 2):
            content = parts[i + 1].strip()
            if len(content) > 50:
                pages.append((parts[i], content))
        
        step = max(1, pages_per_chunk - overlap)
        chunks = []
        for i in range(0, len(pages), step):
            window = pages[i:i + pages_per_chunk]
            if not window:
                break
            # Store the first page tag as the chunk identifier and merge the text of all pages in the window
            first_page_id = window[0][0]
            merged_text = '\n'.join(c for _, c in window)
            chunks.append((first_page_id, merged_text))
            
        return chunks
    


    def build_records(self , text_file: Path) -> List[ChunkRecord]:
        metadata = self.load_meta_data(text_file)
        strategy = get_strategy(text_file.stem)
        version_id = metadata.get("version_id", text_file.stem)

        print(f"File: {text_file.name} | Strategy: {strategy}")
        raw_text = self.extract_raw_text(text_file)

        if strategy in POETRY_WORKS:
            if strategy == "Diwan":
                clean_text = self.clean_text_poetry(raw_text)
                normalized_text = self.normalize_text(clean_text)   
                chunks = self.chunk_by_genre(normalized_text)

            elif strategy == "Mathnawi":
                clean_text = self.clean_text_poetry(raw_text)
                normalized_text = self.normalize_text(clean_text)   
                chunks = self.chunk_by_line_window(normalized_text)

            records = []
            for ix , chunk in  enumerate(chunks):
                record = ChunkRecord(
                    text_uid=f"{version_id}:{strategy}:{ix}",
                    chunk_id=f"{text_file.stem}_{ix}",
                    author_id=metadata.get("author_id" , ""),
                    author_name=metadata.get("author_name" , ""),
                    book_id=metadata.get("book_id" , text_file.stem),
                    book_title=metadata.get("book_title" , text_file.stem),
                    version_id=version_id,
                    source_path=str(text_file),
                    chunk_index=ix,
                    text=chunk,
                    language_hint=metadata.get("language_hint"),
                )
                records.append(record)

        else:
            clean_text = self.clean_text_prose(raw_text)
            chunks = self.chunk_prose(clean_text)

            records = []
            for ix, (page_id, chunk_text) in enumerate(chunks):
                normalized_chunk = self.normalize_text(chunk_text)
                record = ChunkRecord(
                    text_uid=f"{version_id}:{strategy}:{ix}",
                    chunk_id=f"{text_file.stem}_{page_id}_{ix}",
                    author_id=metadata.get("author_id", ""),
                    author_name=metadata.get("author_name", ""),
                    book_id=metadata.get("book_id", text_file.stem),
                    book_title=metadata.get("book_title", text_file.stem),
                    version_id=metadata.get("version_id", text_file.stem),
                    source_path=str(text_file),
                    chunk_index=ix,
                    text=normalized_chunk,
                    language_hint=metadata.get("language_hint"),
                )
                records.append(record)



        
        return records

    def save_records(self, records: list[ChunkRecord]) -> None:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        output_file = self.output_dir / "chunk_records.jsonl"

        with output_file.open("w", encoding="utf-8") as f:
            for record in records:
                f.write(json.dumps(asdict(record), ensure_ascii=False) + "\n")
    
    
    def run(self) -> List[ChunkRecord]:
        text_files = self.discover_text_files()
        all_records = []

        print(f"Discovered {len(text_files)} text files.")

        for text_file in text_files:
            try:
                records = self.build_records(text_file)
                all_records.extend(records)
            except Exception as e:
                print(f"Error processing {text_file}: {e}")

        print(f"Built {len(all_records)} total records.")
        self.save_records(all_records)
        print("Saved records successfully.")

        return all_records

        