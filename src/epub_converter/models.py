"""Data models for epub-converter."""
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class Chapter:
    """Represents a single chapter (one .cbz file)."""
    file_path: Path
    chapter_number: Optional[float] = None
    chapter_title: Optional[str] = None
    volume_number: Optional[int] = None
    author: Optional[str] = None

    @property
    def display_name(self) -> str:
        """Human-readable name for UI."""
        num = f"{self.chapter_number:g}" if self.chapter_number is not None else "?"
        title = self.chapter_title or ""
        if title:
            return f"Розділ {num} - {title}"
        return f"Розділ {num}"


@dataclass
class Volume:
    """Represents a volume (collection of chapters)."""
    volume_number: int
    chapters: list[Chapter] = field(default_factory=list)
    custom_cover_path: Optional[Path] = None
    cover_page_index: int = 0  # Index of page to use as cover from first chapter

    @property
    def has_custom_cover(self) -> bool:
        """Check if volume has a custom cover set."""
        return self.custom_cover_path is not None

    @property
    def display_name(self) -> str:
        return f"Том {self.volume_number}"


@dataclass
class ConversionConfig:
    """Configuration for the conversion process."""
    input_dir: Path
    output_dir: Path
    title: str
    author: str = ""
    language: str = "uk"
    volumes: list[Volume] = field(default_factory=list)

    @classmethod
    def from_directory(cls, input_dir: Path) -> "ConversionConfig":
        """Create config with defaults from directory name."""
        return cls(
            input_dir=input_dir,
            output_dir=input_dir,
            title=input_dir.name,
            language="uk",
        )
