"""Tests for filename parser."""
import sys
from pathlib import Path

# Add src to path for testing without install
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from epub_converter.parser import (
    extract_author,
    extract_volume_number,
    extract_chapter_number,
    extract_chapter_title,
    parse_cbz_filename,
)


class TestExtractAuthor:
    def test_author_with_underscore(self):
        assert extract_author("AuthorName_Том 1. Розділ 1.cbz") == "AuthorName"
    
    def test_author_with_spaces(self):
        assert extract_author("Author Name_Volume 1. Chapter 1.cbz") == "Author Name"
    
    def test_no_author(self):
        assert extract_author("Том 1. Розділ 1.cbz") is None


class TestExtractVolumeNumber:
    def test_ukrainian_tom(self):
        assert extract_volume_number("Том 1. Розділ 5.cbz") == 1
        assert extract_volume_number("том 12. Розділ 5.cbz") == 12
    
    def test_english_volume(self):
        assert extract_volume_number("Volume 3. Chapter 5.cbz") == 3
        assert extract_volume_number("Vol 5. Chapter 5.cbz") == 5
        assert extract_volume_number("Vol. 7. Chapter 5.cbz") == 7
    
    def test_no_volume(self):
        assert extract_volume_number("Розділ 5.cbz") is None
        assert extract_volume_number("Chapter 5.cbz") is None


class TestExtractChapterNumber:
    def test_ukrainian_rozdil(self):
        assert extract_chapter_number("Том 1. Розділ 5.cbz") == 5.0
        assert extract_chapter_number("Розділ 10.cbz") == 10.0
    
    def test_decimal_chapter(self):
        assert extract_chapter_number("Розділ 5.5.cbz") == 5.5
        assert extract_chapter_number("Chapter 3,5.cbz") == 3.5
    
    def test_english_chapter(self):
        assert extract_chapter_number("Chapter 5.cbz") == 5.0
        assert extract_chapter_number("Ch 12.cbz") == 12.0
        assert extract_chapter_number("Ch. 7.cbz") == 7.0
    
    def test_no_chapter(self):
        assert extract_chapter_number("Random File.cbz") is None


class TestExtractChapterTitle:
    def test_with_title(self):
        assert extract_chapter_title("Розділ 5 - Назва розділу.cbz") == "Назва розділу"
        assert extract_chapter_title("Chapter 3 - The Beginning.cbz") == "The Beginning"
    
    def test_without_title(self):
        assert extract_chapter_title("Розділ 5.cbz") is None
        assert extract_chapter_title("Chapter 3.cbz") is None


class TestParseCbzFilename:
    def test_full_pattern(self):
        path = Path("Author_Том 2. Розділ 15 - Epic Title.cbz")
        chapter = parse_cbz_filename(path)
        
        assert chapter.author == "Author"
        assert chapter.volume_number == 2
        assert chapter.chapter_number == 15.0
        assert chapter.chapter_title == "Epic Title"
    
    def test_english_pattern(self):
        path = Path("Author Name_Volume 1. Chapter 5 - Title Here.cbz")
        chapter = parse_cbz_filename(path)
        
        assert chapter.author == "Author Name"
        assert chapter.volume_number == 1
        assert chapter.chapter_number == 5.0
        assert chapter.chapter_title == "Title Here"
    
    def test_no_volume(self):
        path = Path("Author_Розділ 5 - Title.cbz")
        chapter = parse_cbz_filename(path)
        
        assert chapter.author == "Author"
        assert chapter.volume_number is None
        assert chapter.chapter_number == 5.0
    
    def test_no_title(self):
        path = Path("Author_Том 1. Розділ 5.cbz")
        chapter = parse_cbz_filename(path)
        
        assert chapter.volume_number == 1
        assert chapter.chapter_number == 5.0
        assert chapter.chapter_title is None
