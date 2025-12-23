"""Filename parser for CBZ files."""
import re
from pathlib import Path
from typing import Optional

from .models import Chapter


def extract_author(filename: str) -> Optional[str]:
    """Extract author from filename pattern: (Author)_..."""
    # Pattern: starts with author name followed by underscore
    match = re.match(r"^([^_]+)_", filename)
    if match:
        return match.group(1).strip()
    return None


def extract_volume_number(filename: str) -> Optional[int]:
    """Extract volume number from filename.
    
    Supports: 'Том 1', 'Volume 1', 'Vol 1', 'Vol. 1', 'Vol1'
    """
    patterns = [
        r"[Тт]ом\s*(\d+)",
        r"[Vv]ol(?:ume)?\.?\s*(\d+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, filename)
        if match:
            return int(match.group(1))
    return None


def extract_chapter_number(filename: str) -> Optional[float]:
    """Extract chapter number from filename.
    
    Supports: 'Розділ 1', 'Розділ 1.5', 'Chapter 1', 'Ch 1', 'Ch. 1'
    """
    patterns = [
        r"[Рр]озділ\s*(\d+(?:[.,]\d+)?)",
        r"[Cc]h(?:apter)?\.?\s*(\d+(?:[.,]\d+)?)",
    ]
    for pattern in patterns:
        match = re.search(pattern, filename)
        if match:
            raw = match.group(1).replace(",", ".")
            try:
                return float(raw)
            except ValueError:
                pass
    return None


def extract_chapter_title(filename: str) -> Optional[str]:
    """Extract chapter title from filename.
    
    Expected pattern: ... Розділ X - Title.cbz or ... Chapter X - Title.cbz
    """
    patterns = [
        r"[Рр]озділ\s*\d+(?:[.,]\d+)?\s*[-–—]\s*(.+?)\.cbz$",
        r"[Cc]h(?:apter)?\.?\s*\d+(?:[.,]\d+)?\s*[-–—]\s*(.+?)\.cbz$",
    ]
    for pattern in patterns:
        match = re.search(pattern, filename, re.IGNORECASE)
        if match:
            title = match.group(1).strip()
            if title:
                return title
    return None


def parse_cbz_filename(file_path: Path) -> Chapter:
    """Parse a CBZ filename and return a Chapter object."""
    filename = file_path.name
    stem = file_path.stem

    return Chapter(
        file_path=file_path,
        author=extract_author(filename),
        volume_number=extract_volume_number(filename),
        chapter_number=extract_chapter_number(filename),
        chapter_title=extract_chapter_title(filename),
    )


def find_cover_for_volume(input_dir: Path, volume_number: int) -> Optional[Path]:
    """Find custom cover image for a volume.
    
    Looks for: cover1.jpg, cover1.png, cover1.webp, cover1.jpeg
    Also checks: cover.jpg (fallback for single volume)
    """
    extensions = [".jpg", ".jpeg", ".png", ".webp"]
    
    # Try volume-specific cover first
    for ext in extensions:
        candidate = input_dir / f"cover{volume_number}{ext}"
        if candidate.exists():
            return candidate
    
    # Fallback to generic cover (useful for single volume)
    if volume_number == 1:
        for ext in extensions:
            candidate = input_dir / f"cover{ext}"
            if candidate.exists():
                return candidate
    
    return None
