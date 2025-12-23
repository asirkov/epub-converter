"""Main window for epub-converter GUI."""
import sys
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QThread, Signal, Slot
from PySide6.QtGui import QPixmap, QImage, QFont
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QLineEdit,
    QComboBox,
    QPushButton,
    QFileDialog,
    QListWidget,
    QListWidgetItem,
    QProgressBar,
    QMessageBox,
    QFrame,
    QSizePolicy,
    QSpacerItem,
)

from .models import ConversionConfig, Volume
from .scanner import scan_directory, get_image_from_cbz, get_image_count_from_cbz
from .converter import convert_all_volumes


# Language options
LANGUAGES = [
    ("uk", "Українська"),
    ("en", "English"),
]

# Styles
STYLE_SHEET = """
QMainWindow {
    background-color: #f5f5f5;
}
QLabel {
    color: #333;
}
QLabel#title {
    font-size: 16px;
    font-weight: bold;
    color: #222;
}
QLabel#sectionLabel {
    font-size: 13px;
    color: #555;
    font-weight: 500;
}
QLineEdit {
    padding: 6px 10px;
    border: 1px solid #ccc;
    border-radius: 4px;
    background: white;
    font-size: 13px;
}
QLineEdit:read-only {
    background: #f0f0f0;
}
QPushButton {
    padding: 6px 12px;
    border: 1px solid #ccc;
    border-radius: 4px;
    background: white;
    font-size: 13px;
}
QPushButton:hover {
    background: #e8e8e8;
}
QPushButton:pressed {
    background: #ddd;
}
QPushButton:disabled {
    color: #999;
    background: #f5f5f5;
}
QPushButton#primary {
    background: #4a90d9;
    color: white;
    border: none;
}
QPushButton#primary:hover {
    background: #3a7bc8;
}
QPushButton#primary:disabled {
    background: #a0c4e8;
}
QListWidget {
    border: 1px solid #ddd;
    border-radius: 4px;
    background: white;
    font-size: 14px;
}
QListWidget::item {
    padding: 8px 12px;
    border-bottom: 1px solid #eee;
}
QListWidget::item:selected {
    background: #e3f2fd;
}
QProgressBar {
    border: 1px solid #ccc;
    border-radius: 4px;
    text-align: center;
}
QProgressBar::chunk {
    background: #4a90d9;
}
"""


class ConversionWorker(QThread):
    """Background worker for conversion."""
    progress = Signal(int, int, str)
    finished = Signal(list)
    error = Signal(str)
    
    def __init__(self, config: ConversionConfig):
        super().__init__()
        self.config = config
    
    def run(self):
        try:
            results = convert_all_volumes(
                self.config,
                progress_callback=lambda cur, tot, msg: self.progress.emit(cur, tot, msg)
            )
            self.finished.emit(results)
        except Exception as e:
            self.error.emit(str(e))


class VolumePreviewWidget(QWidget):
    """Widget showing volume preview with cover and chapter list."""
    
    cover_edit_requested = Signal(int)
    cover_reset_requested = Signal(int)
    move_to_prev_volume = Signal(list)
    move_to_next_volume = Signal(list)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.volume: Optional[Volume] = None
        self.config: Optional[ConversionConfig] = None
        self._setup_ui()
    
    def _setup_ui(self):
        # Use grid layout for precise alignment
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(8)
        
        # Row 0: Title (spans both columns, centered)
        self.title_label = QLabel("Том")
        self.title_label.setObjectName("title")
        self.title_label.setAlignment(Qt.AlignCenter)
        self.title_label.setStyleSheet("""
            font-size: 16px;
            font-weight: bold;
            color: #222;
        """)
        grid.addWidget(self.title_label, 0, 0, 1, 2)  # span both columns
        
        # Row 1: Cover image | Chapter list
        self.cover_label = QLabel()
        self.cover_label.setFixedSize(180, 250)
        self.cover_label.setAlignment(Qt.AlignCenter)
        self.cover_label.setStyleSheet(
            "background: #e0e0e0; border-radius: 4px;"
        )
        self.cover_label.setText("Обкладинка")
        grid.addWidget(self.cover_label, 1, 0, alignment=Qt.AlignTop)
        
        self.chapter_list = QListWidget()
        self.chapter_list.setFixedHeight(250)  # same as cover
        self.chapter_list.itemChanged.connect(self._on_chapter_item_changed)
        grid.addWidget(self.chapter_list, 1, 1)
        
        # Row 2: Cover nav buttons | Move buttons
        cover_nav_widget = QWidget()
        cover_nav_layout = QHBoxLayout(cover_nav_widget)
        cover_nav_layout.setContentsMargins(0, 0, 0, 0)
        cover_nav_layout.setSpacing(4)
        
        self.cover_prev_btn = QPushButton("◀")
        self.cover_prev_btn.setFixedWidth(44)
        self.cover_prev_btn.clicked.connect(self._on_cover_prev_page)
        cover_nav_layout.addWidget(self.cover_prev_btn)
        
        self.cover_page_label = QLabel("1/1")
        self.cover_page_label.setAlignment(Qt.AlignCenter)
        self.cover_page_label.setStyleSheet("color: #666; font-size: 12px;")
        cover_nav_layout.addWidget(self.cover_page_label, stretch=1)
        
        self.cover_next_btn = QPushButton("▶")
        self.cover_next_btn.setFixedWidth(44)
        self.cover_next_btn.clicked.connect(self._on_cover_next_page)
        cover_nav_layout.addWidget(self.cover_next_btn)
        
        grid.addWidget(cover_nav_widget, 2, 0)
        
        move_btn_widget = QWidget()
        move_btn_layout = QHBoxLayout(move_btn_widget)
        move_btn_layout.setContentsMargins(0, 0, 0, 0)
        move_btn_layout.setSpacing(8)
        
        self.move_prev_btn = QPushButton("← До попереднього тому")
        self.move_prev_btn.clicked.connect(self._on_move_to_prev)
        move_btn_layout.addWidget(self.move_prev_btn)
        
        move_btn_layout.addStretch()
        
        self.move_next_btn = QPushButton("До наступного тому →")
        self.move_next_btn.clicked.connect(self._on_move_to_next)
        move_btn_layout.addWidget(self.move_next_btn)
        
        grid.addWidget(move_btn_widget, 2, 1)
        
        # Row 3: Cover action buttons (Змінити/Скинути) - reduced top margin
        cover_btn_widget = QWidget()
        cover_btn_layout = QHBoxLayout(cover_btn_widget)
        cover_btn_layout.setContentsMargins(0, 0, 0, 0)
        cover_btn_layout.setSpacing(4)
        
        self.edit_cover_btn = QPushButton("Змінити")
        self.edit_cover_btn.clicked.connect(self._on_edit_cover)
        cover_btn_layout.addWidget(self.edit_cover_btn)
        
        self.reset_cover_btn = QPushButton("Скинути")
        self.reset_cover_btn.clicked.connect(self._on_reset_cover)
        cover_btn_layout.addWidget(self.reset_cover_btn)
        
        grid.addWidget(cover_btn_widget, 3, 0)
        
        # Reduce vertical spacing between rows 2 and 3
        grid.setRowMinimumHeight(3, 0)
        
        # Set column stretch
        grid.setColumnStretch(0, 0)  # cover column - fixed
        grid.setColumnStretch(1, 1)  # info column - stretches
    
    def set_volume(self, volume: Volume, config: ConversionConfig):
        """Set the volume to display."""
        self.volume = volume
        self.config = config
        
        self.title_label.setText(f"{config.title} — Том {volume.volume_number}")
        self._update_cover()
        self.reset_cover_btn.setEnabled(volume.custom_cover_path is not None)
        
        # Update chapter list
        self.chapter_list.blockSignals(True)
        self.chapter_list.clear()
        
        for chapter in volume.chapters:
            # Format: "Розділ X - Title" with filename in grey
            ch_num = f"{chapter.chapter_number:g}" if chapter.chapter_number else "?"
            title_part = f" — {chapter.chapter_title}" if chapter.chapter_title else ""
            display_text = f"Розділ {ch_num}{title_part}"
            
            item = QListWidgetItem()
            item.setText(display_text)
            item.setToolTip(chapter.file_path.name)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Unchecked)
            self.chapter_list.addItem(item)
        
        self.chapter_list.blockSignals(False)
        
        # Update move buttons
        is_volume_one = volume.volume_number == 1
        self._update_move_buttons(is_volume_one)
    
    def get_checked_indices(self) -> list[int]:
        checked = []
        for i in range(self.chapter_list.count()):
            item = self.chapter_list.item(i)
            if item and item.checkState() == Qt.Checked:
                checked.append(i)
        return checked
    
    def _update_cover(self):
        if not self.volume:
            return
        
        pixmap = None
        total_pages = 0
        current_page = self.volume.cover_page_index
        
        if self.volume.custom_cover_path and self.volume.custom_cover_path.exists():
            pixmap = QPixmap(str(self.volume.custom_cover_path))
            self.cover_prev_btn.setEnabled(False)
            self.cover_next_btn.setEnabled(False)
            self.cover_page_label.setText("Власна")
        else:
            if self.volume.chapters:
                cbz_path = self.volume.chapters[0].file_path
                total_pages = get_image_count_from_cbz(cbz_path)
                
                if current_page >= total_pages:
                    current_page = 0
                    self.volume.cover_page_index = 0
                
                img_data = get_image_from_cbz(cbz_path, current_page)
                if img_data:
                    image = QImage()
                    image.loadFromData(img_data)
                    pixmap = QPixmap.fromImage(image)
                
                self.cover_prev_btn.setEnabled(current_page > 0)
                self.cover_next_btn.setEnabled(current_page < total_pages - 1)
                self.cover_page_label.setText(f"{current_page + 1}/{total_pages}")
            else:
                self.cover_prev_btn.setEnabled(False)
                self.cover_next_btn.setEnabled(False)
                self.cover_page_label.setText("—")
        
        if pixmap and not pixmap.isNull():
            scaled = pixmap.scaled(
                self.cover_label.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            self.cover_label.setPixmap(scaled)
        else:
            self.cover_label.clear()
            self.cover_label.setText("Немає")
    
    def _update_move_buttons(self, is_volume_one: bool = False):
        has_checked = len(self.get_checked_indices()) > 0
        self.move_prev_btn.setEnabled(has_checked and not is_volume_one)
        self.move_next_btn.setEnabled(has_checked)
    
    def _on_chapter_item_changed(self, item):
        is_volume_one = self.volume.volume_number == 1 if self.volume else True
        self._update_move_buttons(is_volume_one)
    
    def _on_edit_cover(self):
        if self.volume:
            self.cover_edit_requested.emit(self.volume.volume_number)
    
    def _on_reset_cover(self):
        if self.volume:
            self.cover_reset_requested.emit(self.volume.volume_number)
    
    def _on_cover_prev_page(self):
        if self.volume and not self.volume.has_custom_cover:
            if self.volume.cover_page_index > 0:
                self.volume.cover_page_index -= 1
                self._update_cover()
    
    def _on_cover_next_page(self):
        if self.volume and not self.volume.has_custom_cover and self.volume.chapters:
            total_pages = get_image_count_from_cbz(self.volume.chapters[0].file_path)
            if self.volume.cover_page_index < total_pages - 1:
                self.volume.cover_page_index += 1
                self._update_cover()
    
    def _on_move_to_prev(self):
        checked = self.get_checked_indices()
        if checked:
            self.move_to_prev_volume.emit(checked)
    
    def _on_move_to_next(self):
        checked = self.get_checked_indices()
        if checked:
            self.move_to_next_volume.emit(checked)


class MainWindow(QMainWindow):
    """Main application window."""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("CBZ → EPUB Конвертер")
        self.setFixedSize(950, 700)
        
        self.config: Optional[ConversionConfig] = None
        self.current_volume_index = 0
        self.worker: Optional[ConversionWorker] = None
        self._content_loaded = False
        
        self._setup_ui()
    
    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        self.main_layout = QVBoxLayout(central)
        self.main_layout.setSpacing(16)
        self.main_layout.setContentsMargins(24, 24, 24, 24)
        
        # Welcome section (shown before directory is selected)
        self.welcome_widget = QWidget()
        welcome_layout = QVBoxLayout(self.welcome_widget)
        welcome_layout.setSpacing(24)
        welcome_layout.setContentsMargins(0, 0, 0, 0)
        
        # Top spacer
        welcome_layout.addStretch(1)
        
        # App title
        app_title = QLabel("CBZ → EPUB Конвертер")
        app_title.setAlignment(Qt.AlignCenter)
        app_title.setStyleSheet("""
            font-size: 32px;
            font-weight: bold;
            color: #333;
        """)
        welcome_layout.addWidget(app_title)
        
        # Subtitle
        app_subtitle = QLabel("Конвертуйте манґу з CBZ архівів в EPUB книги")
        app_subtitle.setAlignment(Qt.AlignCenter)
        app_subtitle.setStyleSheet("""
            font-size: 14px;
            color: #666;
        """)
        welcome_layout.addWidget(app_subtitle)
        
        welcome_layout.addSpacing(32)
        
        # Directory picker in welcome screen - grid for alignment
        dir_welcome_grid = QGridLayout()
        dir_welcome_grid.setHorizontalSpacing(8)
        dir_welcome_grid.setVerticalSpacing(0)
        dir_welcome_grid.setContentsMargins(0, 0, 0, 0)
        
        self.dir_input = QLineEdit()
        self.dir_input.setPlaceholderText("Оберіть директорію з CBZ файлами...")
        self.dir_input.setReadOnly(True)
        self.dir_input.setFixedWidth(400)
        self.dir_input.setFixedHeight(32)
        dir_welcome_grid.addWidget(self.dir_input, 0, 0)
        
        self.find_btn = QPushButton("Огляд...")
        self.find_btn.setFixedHeight(32)
        self.find_btn.clicked.connect(self._on_find_directory)
        dir_welcome_grid.addWidget(self.find_btn, 0, 1)
        
        dir_welcome_grid.setRowMinimumHeight(0, 32)
        
        dir_welcome_container = QWidget()
        dir_welcome_container.setLayout(dir_welcome_grid)
        welcome_layout.addWidget(dir_welcome_container, alignment=Qt.AlignCenter)
        
        # Bottom spacer
        welcome_layout.addStretch(2)
        
        self.main_layout.addWidget(self.welcome_widget)
        
        # Content container (hidden initially)
        self.content_widget = QWidget()
        self.content_widget.setVisible(False)
        self._setup_content_ui()
        self.main_layout.addWidget(self.content_widget)
    
    def _setup_content_ui(self):
        """Setup the main content UI (shown after directory is selected)."""
        content_layout = QVBoxLayout(self.content_widget)
        content_layout.setSpacing(16)
        content_layout.setContentsMargins(0, 0, 0, 0)
        
        # Metadata section - use grid for alignment
        meta_layout = QGridLayout()
        meta_layout.setHorizontalSpacing(16)
        meta_layout.setVerticalSpacing(4)
        meta_layout.setContentsMargins(0, 0, 0, 0)
        
        title_label = QLabel("Назва")
        title_label.setObjectName("sectionLabel")
        meta_layout.addWidget(title_label, 0, 0)
        
        author_label = QLabel("Автор")
        author_label.setObjectName("sectionLabel")
        meta_layout.addWidget(author_label, 0, 1)
        
        lang_label = QLabel("Мова")
        lang_label.setObjectName("sectionLabel")
        meta_layout.addWidget(lang_label, 0, 2)
        
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Назва манги...")
        meta_layout.addWidget(self.title_input, 1, 0)
        
        self.author_input = QLineEdit()
        self.author_input.setPlaceholderText("Автор...")
        meta_layout.addWidget(self.author_input, 1, 1)
        
        self.lang_combo = QComboBox()
        for code, name in LANGUAGES:
            self.lang_combo.addItem(name, code)
        meta_layout.addWidget(self.lang_combo, 1, 2)
        
        meta_layout.setColumnStretch(0, 3)
        meta_layout.setColumnStretch(1, 2)
        meta_layout.setColumnStretch(2, 1)
        
        content_layout.addLayout(meta_layout)
        
        # Volume preview section
        preview_layout = QHBoxLayout()
        preview_layout.setSpacing(12)
        preview_layout.setAlignment(Qt.AlignTop)
        
        # Left arrow
        self.prev_btn = QPushButton("◀")
        self.prev_btn.setFixedSize(40, 150)
        self.prev_btn.setStyleSheet("font-size: 16px;")
        self.prev_btn.clicked.connect(self._on_prev_volume)
        preview_layout.addWidget(self.prev_btn)
        
        # Volume preview
        self.volume_preview = VolumePreviewWidget()
        self.volume_preview.cover_edit_requested.connect(self._on_edit_cover)
        self.volume_preview.cover_reset_requested.connect(self._on_reset_cover)
        self.volume_preview.move_to_prev_volume.connect(self._on_move_chapters_to_prev)
        self.volume_preview.move_to_next_volume.connect(self._on_move_chapters_to_next)
        preview_layout.addWidget(self.volume_preview, stretch=1)
        
        # Right arrow
        self.next_btn = QPushButton("▶")
        self.next_btn.setFixedSize(40, 150)
        self.next_btn.setStyleSheet("font-size: 16px;")
        self.next_btn.clicked.connect(self._on_next_volume)
        preview_layout.addWidget(self.next_btn)
        
        content_layout.addLayout(preview_layout)
        
        # Progress section
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setFixedHeight(24)
        content_layout.addWidget(self.progress_bar)
        
        self.progress_label = QLabel("")
        self.progress_label.setAlignment(Qt.AlignCenter)
        self.progress_label.setStyleSheet("color: #666; font-size: 13px;")
        self.progress_label.setVisible(False)
        content_layout.addWidget(self.progress_label)
        
        # Bottom buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)
        
        self.summary_label = QLabel("")
        self.summary_label.setStyleSheet("color: #666; font-size: 13px;")
        btn_layout.addWidget(self.summary_label)
        
        btn_layout.addStretch()
        
        self.cancel_btn = QPushButton("Скасувати")
        self.cancel_btn.clicked.connect(self._on_cancel)
        btn_layout.addWidget(self.cancel_btn)
        
        self.convert_btn = QPushButton("Конвертувати")
        self.convert_btn.setObjectName("primary")
        self.convert_btn.setEnabled(False)
        self.convert_btn.clicked.connect(self._on_convert)
        btn_layout.addWidget(self.convert_btn)
        
        content_layout.addLayout(btn_layout)
    
    def _on_cancel(self):
        """Return to welcome screen."""
        self.content_widget.setVisible(False)
        self.welcome_widget.setVisible(True)
        self.dir_input.clear()
        self.config = None
        self._content_loaded = False
        self.convert_btn.setEnabled(False)
    
    def _on_find_directory(self):
        path = QFileDialog.getExistingDirectory(
            self,
            "Оберіть директорію з CBZ файлами",
            str(Path.home())
        )
        if path:
            self.dir_input.setText(path)
            self._load_directory(path)
    
    def _load_directory(self, dir_path: str):
        path = Path(dir_path)
        if not path.is_dir():
            QMessageBox.warning(self, "Помилка", f"Директорія не знайдена: {dir_path}")
            return
        
        self.config = scan_directory(path)
        
        if not self.config.volumes:
            QMessageBox.warning(self, "Помилка", "CBZ файли не знайдено в директорії.")
            return
        
        # Show content UI, hide welcome screen
        if not self._content_loaded:
            self.welcome_widget.setVisible(False)
            self.content_widget.setVisible(True)
            self._content_loaded = True
        
        # Update UI
        self.title_input.setText(self.config.title)
        self.author_input.setText(self.config.author)
        
        idx = self.lang_combo.findData("uk")
        if idx >= 0:
            self.lang_combo.setCurrentIndex(idx)
        
        self.current_volume_index = 0
        self._update_volume_preview()
        self._update_navigation()
        self.convert_btn.setEnabled(True)
        self._update_summary()
    
    def _update_volume_preview(self):
        if not self.config or not self.config.volumes:
            return
        
        self.config.title = self.title_input.text() or self.config.title
        self.config.author = self.author_input.text()
        self.config.language = self.lang_combo.currentData()
        
        volume = self.config.volumes[self.current_volume_index]
        self.volume_preview.set_volume(volume, self.config)
    
    def _update_navigation(self):
        has_volumes = bool(self.config and self.config.volumes)
        num_volumes = len(self.config.volumes) if has_volumes else 0
        
        self.prev_btn.setEnabled(has_volumes and self.current_volume_index > 0)
        self.next_btn.setEnabled(has_volumes and self.current_volume_index < num_volumes - 1)
    
    def _update_summary(self):
        if not self.config:
            return
        total_chapters = sum(len(v.chapters) for v in self.config.volumes)
        self.summary_label.setText(
            f"Знайдено: {len(self.config.volumes)} том(ів), {total_chapters} розділ(ів)"
        )
    
    def _on_prev_volume(self):
        if self.current_volume_index > 0:
            self.current_volume_index -= 1
            self._update_volume_preview()
            self._update_navigation()
    
    def _on_next_volume(self):
        if self.config and self.current_volume_index < len(self.config.volumes) - 1:
            self.current_volume_index += 1
            self._update_volume_preview()
            self._update_navigation()
    
    def _on_edit_cover(self, volume_number: int):
        if not self.config:
            return
        
        path, _ = QFileDialog.getOpenFileName(
            self,
            f"Обкладинка для тому {volume_number}",
            str(self.config.input_dir),
            "Зображення (*.jpg *.jpeg *.png *.webp)"
        )
        
        if path:
            for vol in self.config.volumes:
                if vol.volume_number == volume_number:
                    vol.custom_cover_path = Path(path)
                    break
            self._update_volume_preview()
    
    def _on_reset_cover(self, volume_number: int):
        if not self.config:
            return
        
        for vol in self.config.volumes:
            if vol.volume_number == volume_number:
                vol.custom_cover_path = None
                vol.cover_page_index = 0
                break
        self._update_volume_preview()
    
    def _on_move_chapters_to_prev(self, chapter_indices: list[int]):
        if not self.config:
            return
        
        current_vol = self.config.volumes[self.current_volume_index]
        target_vol_number = current_vol.volume_number - 1
        
        if target_vol_number < 1:
            return
        
        prev_vol = None
        for vol in self.config.volumes:
            if vol.volume_number == target_vol_number:
                prev_vol = vol
                break
        
        if prev_vol is None:
            prev_vol = Volume(volume_number=target_vol_number, chapters=[])
            self.config.volumes.append(prev_vol)
            self.config.volumes.sort(key=lambda v: v.volume_number)
            self.current_volume_index = self.config.volumes.index(current_vol)
        
        chapters_to_move = [current_vol.chapters[i] for i in sorted(chapter_indices, reverse=True)]
        
        for i in sorted(chapter_indices, reverse=True):
            current_vol.chapters.pop(i)
        
        for ch in reversed(chapters_to_move):
            prev_vol.chapters.append(ch)
        
        self._sort_volume_chapters(current_vol)
        self._sort_volume_chapters(prev_vol)
        self._cleanup_empty_volumes()
        self._update_volume_preview()
        self._update_navigation()
        self._update_summary()
    
    def _on_move_chapters_to_next(self, chapter_indices: list[int]):
        if not self.config:
            return
        
        current_vol = self.config.volumes[self.current_volume_index]
        target_vol_number = current_vol.volume_number + 1
        
        next_vol = None
        for vol in self.config.volumes:
            if vol.volume_number == target_vol_number:
                next_vol = vol
                break
        
        if next_vol is None:
            next_vol = Volume(volume_number=target_vol_number, chapters=[])
            self.config.volumes.append(next_vol)
            self.config.volumes.sort(key=lambda v: v.volume_number)
        
        chapters_to_move = [current_vol.chapters[i] for i in sorted(chapter_indices, reverse=True)]
        
        for i in sorted(chapter_indices, reverse=True):
            current_vol.chapters.pop(i)
        
        for ch in chapters_to_move:
            next_vol.chapters.insert(0, ch)
        
        self._sort_volume_chapters(current_vol)
        self._sort_volume_chapters(next_vol)
        self._cleanup_empty_volumes()
        self._update_volume_preview()
        self._update_navigation()
        self._update_summary()
    
    def _sort_volume_chapters(self, volume: Volume):
        volume.chapters.sort(key=lambda ch: (ch.chapter_number or 0, ch.file_path.name))
        volume.cover_page_index = 0
    
    def _cleanup_empty_volumes(self):
        if not self.config:
            return
        
        self.config.volumes = [v for v in self.config.volumes if v.chapters]
        
        if self.current_volume_index >= len(self.config.volumes):
            self.current_volume_index = max(0, len(self.config.volumes) - 1)
    
    def _on_convert(self):
        if not self.config:
            return
        
        output_dir = QFileDialog.getExistingDirectory(
            self,
            "Оберіть папку для збереження",
            str(self.config.input_dir)
        )
        
        if not output_dir:
            return
        
        self.config.title = self.title_input.text() or self.config.title
        self.config.author = self.author_input.text()
        self.config.language = self.lang_combo.currentData()
        self.config.output_dir = Path(output_dir)
        
        self.convert_btn.setEnabled(False)
        self.find_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        
        self.worker = ConversionWorker(self.config)
        self.worker.progress.connect(self._on_progress)
        self.worker.finished.connect(self._on_conversion_finished)
        self.worker.error.connect(self._on_conversion_error)
        self.worker.start()
    
    @Slot(int, int, str)
    def _on_progress(self, current: int, total: int, message: str):
        percent = int((current / total) * 100) if total > 0 else 0
        self.progress_bar.setValue(percent)
        self.progress_label.setVisible(True)
        self.progress_label.setText(f"{message} ({current}/{total})")
    
    @Slot(list)
    def _on_conversion_finished(self, results: list):
        self.progress_bar.setVisible(False)
        self.progress_label.setVisible(False)
        self.convert_btn.setEnabled(True)
        self.find_btn.setEnabled(True)
        
        QMessageBox.information(
            self,
            "Готово",
            f"Успішно створено {len(results)} EPUB файл(ів)!"
        )
    
    @Slot(str)
    def _on_conversion_error(self, error: str):
        self.progress_bar.setVisible(False)
        self.progress_label.setVisible(False)
        self.convert_btn.setEnabled(True)
        self.find_btn.setEnabled(True)
        
        QMessageBox.critical(self, "Помилка", f"Помилка конвертації: {error}")


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE_SHEET)
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
