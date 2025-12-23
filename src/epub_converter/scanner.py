"""Scanner module: scans directory and groups files into volumes."""
import zipfile
from pathlib import Path
from typing import Optional

from .models import Chapter, Volume, ConversionConfig
from .parser import parse_cbz_filename, find_cover_for_volume


def get_image_count_from_cbz(cbz_path: Path) -> int:
    """Get the number of images in a CBZ archive."""
    image_extensions = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
    
    try:
        with zipfile.ZipFile(cbz_path, "r") as zf:
            image_files = [n for n in zf.namelist() if Path(n).suffix.lower() in image_extensions]
            return len(image_files)
    except (zipfile.BadZipFile, OSError):
        pass
    return 0


def get_image_from_cbz(cbz_path: Path, index: int = 0) -> Optional[bytes]:
    """Extract image at given index from a CBZ archive."""
    image_extensions = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
    
    try:
        with zipfile.ZipFile(cbz_path, "r") as zf:
            # Get all image files sorted by name
            image_files = sorted(
                [n for n in zf.namelist() if Path(n).suffix.lower() in image_extensions]
            )
            if image_files and 0 <= index < len(image_files):
                return zf.read(image_files[index])
    except (zipfile.BadZipFile, OSError):
        pass
    return None


def get_first_image_from_cbz(cbz_path: Path) -> Optional[bytes]:
    """Extract first image from a CBZ archive (for cover preview)."""
    return get_image_from_cbz(cbz_path, 0)


def scan_directory(input_dir: Path) -> ConversionConfig:
    """Scan directory for CBZ files and group them into volumes."""
    config = ConversionConfig.from_directory(input_dir)
    
    # Find all CBZ files
    cbz_files = sorted(input_dir.glob("*.cbz"))
    if not cbz_files:
        return config
    
    # Parse all files
    chapters: list[Chapter] = []
    for cbz_file in cbz_files:
        chapter = parse_cbz_filename(cbz_file)
        chapters.append(chapter)
    
    # Extract author from first file if available
    for ch in chapters:
        if ch.author:
            config.author = ch.author
            break
    
    # Group by volume
    volume_dict: dict[int, list[Chapter]] = {}
    has_volume_info = any(ch.volume_number is not None for ch in chapters)
    
    if has_volume_info:
        # Group by detected volume numbers
        for ch in chapters:
            vol_num = ch.volume_number or 0  # 0 for chapters without volume
            volume_dict.setdefault(vol_num, []).append(ch)
    else:
        # All chapters go to volume 1 (user will need to split manually)
        volume_dict[1] = chapters
    
    # Sort chapters within each volume
    for vol_num in volume_dict:
        volume_dict[vol_num].sort(
            key=lambda ch: (ch.chapter_number or 0, ch.file_path.name)
        )
    
    # Create Volume objects
    volumes: list[Volume] = []
    for vol_num in sorted(volume_dict.keys()):
        vol_chapters = volume_dict[vol_num]
        
        # Find custom cover
        custom_cover = find_cover_for_volume(input_dir, vol_num)
        
        volume = Volume(
            volume_number=vol_num,
            chapters=vol_chapters,
            custom_cover_path=custom_cover,
        )
        volumes.append(volume)
    
    config.volumes = volumes
    return config


def rescan_with_manual_splits(
    config: ConversionConfig,
    split_indices: list[int]
) -> ConversionConfig:
    """Re-group chapters into volumes based on manual split points.
    
    Args:
        config: Current configuration with all chapters
        split_indices: List of chapter indices where new volumes start.
                      E.g., [0, 10, 20] means Vol1: 0-9, Vol2: 10-19, Vol3: 20+
    
    Returns:
        Updated config with new volume groupings.
    """
    # Flatten all chapters
    all_chapters = []
    for vol in config.volumes:
        all_chapters.extend(vol.chapters)
    
    # Sort by chapter number
    all_chapters.sort(key=lambda ch: (ch.chapter_number or 0, ch.file_path.name))
    
    if not split_indices:
        split_indices = [0]
    
    # Ensure first split is at 0
    if split_indices[0] != 0:
        split_indices = [0] + split_indices
    
    # Create new volumes
    new_volumes: list[Volume] = []
    split_indices.append(len(all_chapters))  # Add end marker
    
    for i in range(len(split_indices) - 1):
        start_idx = split_indices[i]
        end_idx = split_indices[i + 1]
        vol_chapters = all_chapters[start_idx:end_idx]
        
        if vol_chapters:
            vol_num = i + 1
            custom_cover = find_cover_for_volume(config.input_dir, vol_num)
            
            volume = Volume(
                volume_number=vol_num,
                chapters=vol_chapters,
                custom_cover_path=custom_cover,
            )
            new_volumes.append(volume)
    
    config.volumes = new_volumes
    return config
