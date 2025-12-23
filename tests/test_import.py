"""Basic import tests for epub_converter."""


def test_import():
    import epub_converter
    assert hasattr(epub_converter, "__version__")
    assert epub_converter.__version__ == "0.1.0"


def test_import_models():
    from epub_converter.models import Chapter, Volume, ConversionConfig
    assert Chapter is not None
    assert Volume is not None
    assert ConversionConfig is not None


def test_import_parser():
    from epub_converter.parser import (
        extract_volume_number,
        extract_chapter_number,
        extract_chapter_title,
        extract_author,
    )
    assert extract_volume_number is not None
    assert extract_chapter_number is not None
