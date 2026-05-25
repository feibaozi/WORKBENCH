import os
from datetime import datetime

from PyQt5.QtWidgets import QListWidget, QListWidgetItem
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QIcon, QPixmap
from PIL import Image


class ImageToPdfConverter(QThread):
    progress_updated = pyqtSignal(int, str)
    conversion_finished = pyqtSignal(bool, str)

    def __init__(self, image_files, output_path, page_size, orientation, margin_mm, scale_mode):
        super().__init__()
        self.image_files = image_files
        self.output_path = output_path
        self.page_size = page_size
        self.orientation = orientation
        self.margin_mm = margin_mm
        self.scale_mode = scale_mode

    def mm_to_pixels(self, mm, dpi=300):
        return int(mm * dpi / 25.4)

    def run(self):
        try:
            total_files = len(self.image_files)

            if total_files == 0:
                self.conversion_finished.emit(False, "没有需要转换的图片文件")
                return

            page_sizes = {
                "A4": (210, 297),
                "Letter": (215.9, 279.4),
                "Legal": (215.9, 355.6)
            }

            width_mm, height_mm = page_sizes.get(self.page_size, (210, 297))

            if self.orientation == "Landscape":
                width_mm, height_mm = height_mm, width_mm

            margin_px = self.mm_to_pixels(self.margin_mm)
            page_width_px = self.mm_to_pixels(width_mm)
            page_height_px = self.mm_to_pixels(height_mm)

            images = []

            for i, image_path in enumerate(self.image_files):
                progress = int((i + 1) / total_files * 100)
                self.progress_updated.emit(progress, f"正在处理: {os.path.basename(image_path)}")

                try:
                    img = Image.open(image_path)
                    if img.mode in ('RGBA', 'P'):
                        img = img.convert('RGB')
                    images.append(img)
                except Exception as e:
                    self.conversion_finished.emit(False, f"处理文件 {image_path} 时出错: {str(e)}")
                    return

            if images:
                first_img = images[0]
                first_img.save(
                    self.output_path,
                    save_all=True,
                    append_images=images[1:],
                    resolution=300,
                    quality=95
                )

            self.conversion_finished.emit(True, f"PDF文件已生成: {self.output_path}")

        except Exception as e:
            self.conversion_finished.emit(False, f"转换失败: {str(e)}")


class ImageListWidget(QListWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setDragDropMode(QListWidget.InternalMove)
        self.setSelectionMode(QListWidget.ExtendedSelection)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        if event.mimeData().hasUrls():
            event.setDropAction(Qt.CopyAction)
            event.accept()
            for url in event.mimeData().urls():
                if url.isLocalFile():
                    path = url.toLocalFile()
                    if self.is_valid_image(path) and not self.contains_file(path):
                        self.add_image_item(path)

    def is_valid_image(self, path):
        valid_extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.gif', '.tiff', '.webp']
        ext = os.path.splitext(path)[1].lower()
        return ext in valid_extensions

    def contains_file(self, path):
        for i in range(self.count()):
            item = self.item(i)
            if item and item.data(Qt.UserRole) == path:
                return True
        return False

    def add_image_item(self, path):
        file_name = os.path.basename(path)
        file_size = os.path.getsize(path)
        size_str = self.format_size(file_size)

        item = QListWidgetItem(f"{file_name} ({size_str})")
        item.setData(Qt.UserRole, path)

        try:
            pixmap = QPixmap(path)
            pixmap = pixmap.scaled(48, 48, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            item.setIcon(QIcon(pixmap))
        except Exception:
            pass

        self.addItem(item)

    def format_size(self, size_bytes):
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.2f} KB"
        else:
            return f"{size_bytes / (1024 * 1024):.2f} MB"

    def get_all_files(self):
        files = []
        for i in range(self.count()):
            item = self.item(i)
            if item:
                files.append(item.data(Qt.UserRole))
        return files
