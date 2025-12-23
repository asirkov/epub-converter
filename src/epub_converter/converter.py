"""Core converter: CBZ to EPUB conversion logic."""
import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import Callable, Optional
import re

from ebooklib import epub

from .models import Chapter, Volume, ConversionConfig
from .scanner import get_first_image_from_cbz


def extract_image_number(filename: str) -> int:
    """Extract numeric part from image filename for sorting."""
    nums = re.findall(r"\d+", filename)
    return int(nums[-1]) if nums else 0


def convert_volume_to_epub(
    volume: Volume,
    config: ConversionConfig,
    output_dir: Path,
    progress_callback: Optional[Callable[[int, int, str], None]] = None,
) -> Path:
    """Convert a single volume to EPUB.
    
    Args:
        volume: Volume to convert
        config: Conversion configuration
        output_dir: Directory for output EPUB
        progress_callback: Optional callback(current, total, message)
    
    Returns:
        Path to created EPUB file.
    """
    book = epub.EpubBook()
    
    # Metadata
    vol_id = f"{config.title}-volume{volume.volume_number}"
    book.set_identifier(vol_id)
    
    if config.language == "uk":
        vol_title = f"{config.title}, Том {volume.volume_number}"
    else:
        vol_title = f"{config.title}, Volume {volume.volume_number}"
    book.set_title(vol_title)
    
    if config.language:
        book.set_language(config.language)
    if config.author:
        book.add_author(config.author)
    
    toc: list[epub.Link] = []
    spine: list = ["nav"]
    image_counter = 0
    cover_set = False
    
    total_chapters = len(volume.chapters)
    
    with tempfile.TemporaryDirectory() as tmpdir_str:
        tmpdir = Path(tmpdir_str)
        
        for chapter_idx, chapter in enumerate(volume.chapters):
            if progress_callback:
                progress_callback(
                    chapter_idx + 1,
                    total_chapters,
                    f"Том {volume.volume_number}: {chapter.display_name}"
                )
            
            # Extract CBZ
            extract_dir = tmpdir / f"ch{chapter_idx}"
            extract_dir.mkdir(exist_ok=True)
            
            try:
                with zipfile.ZipFile(chapter.file_path, "r") as zf:
                    zf.extractall(extract_dir)
            except (zipfile.BadZipFile, OSError):
                continue
            
            # Find all images
            image_extensions = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
            image_files = sorted(
                [f for f in extract_dir.rglob("*") if f.suffix.lower() in image_extensions],
                key=lambda f: extract_image_number(f.name)
            )
            
            if not image_files:
                continue
            
            chapter_title = chapter.display_name
            first_page_xhtml = None
            
            for img_idx, img_path in enumerate(image_files):
                img_data = img_path.read_bytes()
                ext = img_path.suffix.lower()
                
                # Normalize extension for media type
                if ext == ".jpg":
                    ext = ".jpeg"
                media_type = f"image/{ext[1:]}"
                if ext == ".webp":
                    media_type = "image/webp"
                
                image_name = f"image_{image_counter:05d}{ext}"
                image_counter += 1
                
                # Add image to book
                epub_image = epub.EpubItem(
                    uid=image_name,
                    file_name=f"images/{image_name}",
                    media_type=media_type,
                )
                epub_image.set_content(img_data)
                book.add_item(epub_image)
                
                # Create XHTML page
                page_title = f"{chapter_title} - Сторінка {img_idx + 1}"
                xhtml_filename = f"page_{volume.volume_number:02d}_{chapter_idx:03d}_{img_idx:04d}.xhtml"
                
                page_html = f'''<html xmlns="http://www.w3.org/1999/xhtml">
<head>
    <title>{page_title}</title>
    <style>
        body {{ margin: 0; padding: 0; text-align: center; }}
        img {{ max-width: 100%; max-height: 100%; }}
    </style>
</head>
<body>
    <div><img src="images/{image_name}" alt="{page_title}"/></div>
</body>
</html>'''
                
                page_item = epub.EpubHtml(
                    title=page_title,
                    file_name=xhtml_filename,
                )
                page_item.set_content(page_html)
                book.add_item(page_item)
                spine.append(page_item)
                
                # First page of chapter goes to TOC
                if img_idx == 0:
                    first_page_xhtml = xhtml_filename
                
                # Set cover from custom cover or specified page index
                if not cover_set:
                    if volume.custom_cover_path and volume.custom_cover_path.exists():
                        cover_data = volume.custom_cover_path.read_bytes()
                        book.set_cover("cover.jpg", cover_data)
                        cover_set = True
                    elif chapter_idx == 0 and img_idx == volume.cover_page_index:
                        # Use specified page from first chapter as cover
                        book.set_cover("cover.jpg", img_data)
                        cover_set = True
            
            # Add chapter to TOC
            if first_page_xhtml:
                toc.append(epub.Link(first_page_xhtml, chapter_title, f"ch{chapter_idx}"))
            
            # Clean up chapter temp dir
            shutil.rmtree(extract_dir, ignore_errors=True)
    
    # Finalize book
    book.toc = tuple(toc)
    book.spine = spine
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    
    # Generate output filename
    if config.language == "uk":
        vol_suffix = f", Том {volume.volume_number}"
    else:
        vol_suffix = f", Volume {volume.volume_number}"
    
    safe_title = "".join(c for c in config.title if c.isalnum() or c in " -_").strip()
    output_filename = f"{safe_title}{vol_suffix}.epub"
    output_path = output_dir / output_filename
    
    # Write EPUB
    epub.write_epub(str(output_path), book)
    return output_path


def convert_all_volumes(
    config: ConversionConfig,
    progress_callback: Optional[Callable[[int, int, str], None]] = None,
) -> list[Path]:
    """Convert all volumes in the configuration.
    
    Args:
        config: Conversion configuration
        progress_callback: Optional callback(current, total, message)
    
    Returns:
        List of paths to created EPUB files.
    """
    output_dir = config.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    
    results: list[Path] = []
    total_volumes = len(config.volumes)
    
    for vol_idx, volume in enumerate(config.volumes):
        if progress_callback:
            progress_callback(
                vol_idx + 1,
                total_volumes,
                f"Конвертую {volume.display_name}..."
            )
        
        output_path = convert_volume_to_epub(volume, config, output_dir, progress_callback)
        results.append(output_path)
    
    return results
