"""
Módulo de Abas de Documentos (Multi-Tab Document Architecture).

Permite que o Leitor de PDF abra múltiplos arquivos em abas simultâneas,
cada um com visualizador, miniaturas, sumário e histórico de desfazer/refazer
totalmente independentes.
"""

import os
import sys

sys.modules["pymupdf.layout"] = None

import pymupdf
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from pdf_viewer import PDFViewer
from thumbnails import SidebarWidget


class DocumentTab(QWidget):
    """Representa uma aba individual contendo um documento PDF completo."""

    pageChanged = pyqtSignal(object, int, int)       # (self, curr_page, total_pages)
    zoomChanged = pyqtSignal(object, float)          # (self, zoom)
    statusMessage = pyqtSignal(object, str)          # (self, msg)
    documentModified = pyqtSignal(object)            # (self)
    documentReplaced = pyqtSignal(object)            # (self)

    def __init__(self, main_window, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.file_path = None
        self.doc = None
        self.is_modified = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.splitter = QSplitter(Qt.Orientation.Horizontal, self)

        self.sidebar = SidebarWidget(self)
        self.sidebar.pageSelected.connect(self._on_sidebar_page_selected)
        self.sidebar.exportPagePdfRequested.connect(self.main_window.prompt_export_page_pdf)
        self.sidebar.exportPageImageRequested.connect(self.main_window.prompt_export_page_image)
        self.sidebar.splitPagesRequested.connect(self.main_window.prompt_split_pages)
        self.sidebar.addTextPageRequested.connect(self.main_window.prompt_add_text_page)
        self.sidebar.importPdfRequested.connect(self.main_window.prompt_import_pdf)
        self.sidebar.importImageRequested.connect(self.main_window.prompt_import_image)
        self.sidebar.rotatePageRequested.connect(self.main_window._prompt_rotate_specific_page)
        self.sidebar.deletePageRequested.connect(self.main_window._prompt_delete_specific_page)
        self.sidebar.ocrPageRequested.connect(self.main_window.prompt_ocr_page)
        self.splitter.addWidget(self.sidebar)

        self.viewer = PDFViewer(self)
        self.viewer.pageChanged.connect(self._on_viewer_page_changed)
        self.viewer.zoomChanged.connect(self._on_viewer_zoom_changed)
        self.viewer.statusMessage.connect(self._on_viewer_status_message)
        self.viewer.documentModified.connect(self._on_viewer_document_modified)
        self.viewer.aboutToModify.connect(self.sidebar.thumbnail_list.pause)
        self.viewer.documentReplaced.connect(self._on_viewer_document_replaced)
        self.splitter.addWidget(self.viewer)

        self.splitter.setSizes([256, 980])
        layout.addWidget(self.splitter)

    @property
    def tab_name(self) -> str:
        if self.file_path:
            return os.path.basename(self.file_path)
        return "Sem Título"

    @property
    def display_title(self) -> str:
        mod = "• " if self.is_modified else ""
        return f"{mod}{self.tab_name}"

    def load_file(self, file_path: str) -> None:
        """Abre e carrega um documento a partir do disco."""
        doc = pymupdf.open(file_path)
        self.doc = doc
        self.file_path = file_path
        self.is_modified = False

        self.viewer.load_document(doc)
        self.sidebar.load_document(doc)

    def load_doc(self, doc, file_path=None) -> None:
        """Carrega um objeto pymupdf.Document existente (ex.: novo ou em memória)."""
        self.doc = doc
        self.file_path = file_path

        self.viewer.load_document(doc)
        self.sidebar.load_document(doc)

    def close_tab(self) -> None:
        """Encerra threads em background e liberta recursos do documento."""
        self.viewer.canvas.finish_inline_edit(commit=False)
        try:
            worker = self.sidebar.thumbnail_list._worker
            if worker and worker.isRunning():
                worker.cancel()
                worker.wait()
        except Exception:
            pass

        if self.doc:
            try:
                self.doc.close()
            except Exception:
                pass
            self.doc = None

        self.viewer.doc = None
        self.viewer.clear_render_cache()
        self.viewer.canvas.pixmap = None

    def _on_sidebar_page_selected(self, page_idx: int) -> None:
        self.viewer.go_to_page(page_idx)

    def _on_viewer_page_changed(self, current_page: int, total_pages: int) -> None:
        self.sidebar.highlight_page(current_page - 1)
        self.pageChanged.emit(self, current_page, total_pages)

    def _on_viewer_zoom_changed(self, zoom: float) -> None:
        self.zoomChanged.emit(self, zoom)

    def _on_viewer_status_message(self, msg: str) -> None:
        self.statusMessage.emit(self, msg)

    def _on_viewer_document_modified(self) -> None:
        self.is_modified = self.viewer.has_unsaved_changes
        thumbnails = self.sidebar.thumbnail_list
        if self.doc and thumbnails.count() == len(self.doc):
            thumbnails.refresh_page(self.doc, self.viewer.last_changed_page)
        elif self.doc:
            self.sidebar.load_document(self.doc)
        self.documentModified.emit(self)

    def _on_viewer_document_replaced(self) -> None:
        """Desfazer/refazer troca o objeto do documento: atualiza a referência da aba."""
        self.doc = self.viewer.doc
        self.documentReplaced.emit(self)


class WelcomePlaceholderWidget(QWidget):
    """Ecrã inicial limpo e focado exibido quando nenhuma aba está aberta."""

    openRequested = pyqtSignal()
    createFromImagesRequested = pyqtSignal()
    createPdfRequested = pyqtSignal()
    mergeRequested = pyqtSignal()
    splitRequested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        outer.setContentsMargins(32, 32, 32, 32)

        surface = QFrame(self)
        surface.setObjectName("welcomeSurface")
        surface.setMaximumWidth(640)
        card = QVBoxLayout(surface)
        card.setContentsMargins(40, 36, 40, 32)
        card.setSpacing(10)

        eyebrow = QLabel("DOCUMENTOS PDF · DESKTOP")
        eyebrow.setObjectName("welcomeEyebrow")
        eyebrow.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card.addWidget(eyebrow)

        title = QLabel("Leitor e Editor de PDF")
        title.setObjectName("welcomeTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card.addWidget(title)

        subtitle = QLabel(
            "Leia, edite texto e imagens, converta digitalizações com OCR "
            "e organize vários ficheiros em abas numa única janela."
        )
        subtitle.setObjectName("welcomeSubtitle")
        subtitle.setWordWrap(True)
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card.addWidget(subtitle)

        card.addSpacing(12)

        primary_row = QHBoxLayout()
        primary_row.setSpacing(10)
        primary_row.setAlignment(Qt.AlignmentFlag.AlignCenter)

        btn_open = QPushButton("Abrir PDF...")
        btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_open.setObjectName("primaryButton")
        btn_open.setMinimumWidth(150)
        btn_open.clicked.connect(self.openRequested.emit)
        primary_row.addWidget(btn_open)

        btn_create = QPushButton("Criar Novo PDF...")
        btn_create.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_create.setObjectName("secondaryButton")
        btn_create.setMinimumWidth(150)
        btn_create.clicked.connect(self.createPdfRequested.emit)
        primary_row.addWidget(btn_create)

        card.addLayout(primary_row)

        card.addSpacing(12)

        section_lbl = QLabel("ATALHOS RÁPIDOS")
        section_lbl.setObjectName("welcomeSectionLabel")
        section_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card.addWidget(section_lbl)

        quick_row = QHBoxLayout()
        quick_row.setSpacing(8)
        quick_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        for label, signal in (
            ("Imagens → PDF", self.createFromImagesRequested),
            ("Juntar Ficheiros", self.mergeRequested),
            ("Separar Folhas", self.splitRequested),
        ):
            btn = QPushButton(label)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setObjectName("secondaryButton")
            btn.clicked.connect(signal.emit)
            quick_row.addWidget(btn)
        card.addLayout(quick_row)

        card.addSpacing(10)

        hint = QLabel("Arraste ficheiros PDF para esta janela — novos ficheiros abrem sempre em abas.")
        hint.setObjectName("welcomeHint")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setWordWrap(True)
        card.addWidget(hint)

        outer.addWidget(surface, alignment=Qt.AlignmentFlag.AlignCenter)
