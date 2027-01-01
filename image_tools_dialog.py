"""
Diálogos para OCR (Imagem → Texto) e Gestão de Imagens Embutidas no PDF.
"""

from __future__ import annotations

import os
from typing import List, Optional, Tuple

import pymupdf
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSize
from PyQt6.QtGui import QIcon, QImage, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
)

from dialogs import TextEditDialog
from ocr_engine import OcrResult, list_windows_ocr_languages, run_ocr_on_image_bytes


class OcrWorker(QThread):
    """Executa OCR em segundo plano para não bloquear a interface."""

    finished_ocr = pyqtSignal(object)  # OcrResult
    failed_ocr = pyqtSignal(str)

    def __init__(self, image_bytes: bytes, ext: str = "png", language: str = "", engine: str = "auto"):
        super().__init__()
        self.image_bytes = image_bytes
        self.ext = ext
        self.language = language
        self.engine = engine

    def run(self) -> None:
        try:
            result = run_ocr_on_image_bytes(
                self.image_bytes,
                ext=self.ext,
                engine=self.engine,
                language=self.language,
            )
            self.finished_ocr.emit(result)
        except Exception as exc:
            self.failed_ocr.emit(str(exc))


class OcrResultDialog(QDialog):
    """
    Apresenta o resultado do OCR e deixa o utilizador escolher como aplicá-lo:
    - Copiar o texto
    - Inserir camada de texto pesquisável (invisível) sobre a imagem/página
    - Substituir a área da imagem por texto editável (fonte/cor/fundo escolhidos)
    - Criar uma nova página de texto no documento com o texto reconhecido
    """

    def __init__(
        self,
        image_bytes: bytes,
        ext: str = "png",
        title: str = "Reconhecer Texto (OCR)",
        can_replace_area: bool = True,
        parent=None,
    ):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(620, 560)
        self.setModal(True)

        self._image_bytes = image_bytes
        self._ext = ext
        self._worker: Optional[OcrWorker] = None
        self.ocr_result: Optional[OcrResult] = None
        self.chosen_action: Optional[str] = None  # "layer" | "replace" | "new_page"

        self._build_ui(can_replace_area)
        self._load_languages()
        self._start_ocr()

    def _build_ui(self, can_replace_area: bool) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)

        header = QLabel("Converter Imagem em Texto (OCR)")
        header.setObjectName("dialogHeader")
        layout.addWidget(header)

        sub = QLabel(
            "Revise ou edite o texto reconhecido abaixo e escolha como aplicá-lo ao PDF."
        )
        sub.setObjectName("dialogHint")
        sub.setWordWrap(True)
        layout.addWidget(sub)

        # Idioma + botão reprocessar
        top_bar = QHBoxLayout()
        top_bar.setSpacing(8)
        top_bar.addWidget(QLabel("Idioma:"))
        self.combo_lang = QComboBox()
        self.combo_lang.setMinimumWidth(190)
        top_bar.addWidget(self.combo_lang)

        self.btn_rerun = QPushButton("Executar Novamente")
        self.btn_rerun.clicked.connect(self._start_ocr)
        top_bar.addWidget(self.btn_rerun)
        top_bar.addStretch()

        self.lbl_meta = QLabel("")
        self.lbl_meta.setObjectName("dialogHint")
        top_bar.addWidget(self.lbl_meta)
        layout.addLayout(top_bar)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setFixedHeight(8)
        self.progress.setTextVisible(False)
        layout.addWidget(self.progress)

        self.txt_result = QTextEdit()
        self.txt_result.setPlaceholderText("A reconhecer texto da imagem...")
        layout.addWidget(self.txt_result, stretch=1)

        # Opções de estilo (usadas ao substituir por texto editável)
        style_form = QFormLayout()
        style_row = QHBoxLayout()
        style_row.setSpacing(10)

        self.spin_size = QSpinBox()
        self.spin_size.setRange(6, 72)
        self.spin_size.setValue(11)
        style_row.addWidget(QLabel("Fonte (pt):"))
        style_row.addWidget(self.spin_size)

        self.combo_color = QComboBox()
        self.combo_color.addItems(list(TextEditDialog.COLOR_MAP.keys()))
        style_row.addWidget(QLabel("Cor:"))
        style_row.addWidget(self.combo_color)

        self.combo_fill = QComboBox()
        self.combo_fill.addItems(list(TextEditDialog.FILL_MAP.keys()))
        self.combo_fill.setCurrentText("Fundo Branco")
        style_row.addWidget(QLabel("Fundo:"))
        style_row.addWidget(self.combo_fill)
        style_row.addStretch()

        style_form.addRow("Ao substituir imagem:", style_row)
        layout.addLayout(style_form)

        # Ações
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        self.btn_copy = QPushButton("Copiar Texto")
        self.btn_copy.clicked.connect(self._copy_text)
        btn_row.addWidget(self.btn_copy)

        self.btn_new_page = QPushButton("Nova Página de Texto")
        self.btn_new_page.clicked.connect(lambda: self._accept_with("new_page"))
        btn_row.addWidget(self.btn_new_page)

        self.btn_layer = QPushButton("Tornar Pesquisável (OCR)")
        self.btn_layer.setToolTip(
            "Insere uma camada de texto invisível sobre a imagem para permitir Ctrl+F e cópia."
        )
        self.btn_layer.setObjectName("primaryButton")
        self.btn_layer.clicked.connect(lambda: self._accept_with("layer"))
        btn_row.addWidget(self.btn_layer)

        self.btn_replace = QPushButton("Substituir por Texto Editável")
        self.btn_replace.setToolTip(
            "Apaga a imagem nesta área e insere o texto reconhecido com a fonte, cor e fundo escolhidos."
        )
        self.btn_replace.setVisible(can_replace_area)
        self.btn_replace.clicked.connect(lambda: self._accept_with("replace"))
        btn_row.addWidget(self.btn_replace)

        btn_cancel = QPushButton("Fechar")
        btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(btn_cancel)

        layout.addLayout(btn_row)

    def _load_languages(self) -> None:
        self.combo_lang.clear()
        self.combo_lang.addItem("Automático (sistema)", "")
        for item in list_windows_ocr_languages():
            tag = item.get("tag", "")
            name = item.get("name", tag)
            self.combo_lang.addItem(f"{name} ({tag})", tag)

    def _set_busy(self, busy: bool) -> None:
        self.progress.setVisible(busy)
        self.btn_rerun.setEnabled(not busy)
        self.btn_layer.setEnabled(not busy)
        self.btn_replace.setEnabled(not busy)
        self.btn_new_page.setEnabled(not busy)

    def _start_ocr(self) -> None:
        if self._worker and self._worker.isRunning():
            return
        self._set_busy(True)
        self.lbl_meta.setText("A processar...")
        lang = self.combo_lang.currentData() or ""
        self._worker = OcrWorker(self._image_bytes, ext=self._ext, language=lang)
        self._worker.finished_ocr.connect(self._on_ocr_done)
        self._worker.failed_ocr.connect(self._on_ocr_failed)
        self._worker.start()

    def _on_ocr_done(self, result: OcrResult) -> None:
        self._set_busy(False)
        self.ocr_result = result
        self.txt_result.setPlainText(result.text)
        n_lines = len(result.lines)
        lang = result.language or "auto"
        self.lbl_meta.setText(f"{n_lines} linha(s) · {result.engine} ({lang})")
        if not result.text.strip():
            QMessageBox.information(
                self,
                "Sem texto detetado",
                "Não foi encontrado texto legível nesta imagem. Tente ampliar a página ou escolher outro idioma.",
            )

    def _on_ocr_failed(self, err: str) -> None:
        self._set_busy(False)
        self.lbl_meta.setText("Erro no OCR")
        QMessageBox.critical(
            self,
            "Erro ao Executar OCR",
            f"Não foi possível reconhecer o texto:\n{err}",
        )

    def _copy_text(self) -> None:
        text = self.txt_result.toPlainText()
        if text:
            QApplication.clipboard().setText(text)
            self.lbl_meta.setText("Texto copiado para a área de transferência.")

    def _accept_with(self, action: str) -> None:
        if not self.txt_result.toPlainText().strip():
            QMessageBox.warning(self, "Aviso", "Não há texto para aplicar.")
            return
        self.chosen_action = action
        self.accept()

    def get_text(self) -> str:
        return self.txt_result.toPlainText().strip()

    def get_style(self) -> Tuple[int, Tuple[float, float, float], Optional[Tuple[float, float, float]]]:
        size = self.spin_size.value()
        color = TextEditDialog.COLOR_MAP.get(self.combo_color.currentText(), (0.0, 0.0, 0.0))
        fill = TextEditDialog.FILL_MAP.get(self.combo_fill.currentText(), None)
        return size, color, fill

    def closeEvent(self, event) -> None:
        if self._worker and self._worker.isRunning():
            self._worker.wait(2000)
        super().closeEvent(event)


class PageImagesDialog(QDialog):
    """Lista todas as imagens embutidas na página atual para extrair, substituir, apagar ou aplicar OCR."""

    def __init__(self, doc, page_idx: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Imagens na Página {page_idx + 1}")
        self.resize(620, 440)
        self.setModal(True)

        self.doc = doc
        self.page_idx = page_idx
        self.page = doc.load_page(page_idx)
        self.images_info: List[dict] = []
        self.selected_action: Optional[str] = None  # "extract" | "replace" | "delete" | "ocr"
        self.selected_image: Optional[dict] = None
        self.replacement_path: Optional[str] = None

        self._build_ui()
        self._load_images()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)

        header = QLabel(f"Imagens embutidas — Página {self.page_idx + 1}")
        header.setObjectName("dialogHeader")
        layout.addWidget(header)

        hint = QLabel(
            "Selecione uma imagem para guardar em disco, substituir por outra, remover ou converter em texto (OCR)."
        )
        hint.setObjectName("dialogHint")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self.list_widget = QListWidget()
        self.list_widget.setIconSize(QSize(72, 72))
        self.list_widget.currentRowChanged.connect(self._on_selection_changed)
        layout.addWidget(self.list_widget, stretch=1)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        self.btn_ocr = QPushButton("Converter em Texto (OCR)...")
        self.btn_ocr.setObjectName("primaryButton")
        self.btn_ocr.clicked.connect(lambda: self._trigger("ocr"))
        btn_row.addWidget(self.btn_ocr)

        self.btn_replace = QPushButton("Substituir Imagem...")
        self.btn_replace.clicked.connect(self._on_replace)
        btn_row.addWidget(self.btn_replace)

        self.btn_extract = QPushButton("Extrair...")
        self.btn_extract.clicked.connect(self._on_extract)
        btn_row.addWidget(self.btn_extract)

        self.btn_delete = QPushButton("Remover")
        self.btn_delete.setObjectName("dangerButton")
        self.btn_delete.clicked.connect(lambda: self._trigger("delete"))
        btn_row.addWidget(self.btn_delete)

        btn_row.addStretch()
        btn_close = QPushButton("Fechar")
        btn_close.clicked.connect(self.reject)
        btn_row.addWidget(btn_close)

        layout.addLayout(btn_row)
        self._on_selection_changed(-1)

    def _load_images(self) -> None:
        self.list_widget.clear()
        self.images_info = []
        raw_infos = self.page.get_image_info(xrefs=True)
        for idx, info in enumerate(raw_infos, start=1):
            bbox = info.get("bbox")
            xref = info.get("xref", 0)
            if not bbox:
                continue
            rect = pymupdf.Rect(bbox)
            w = info.get("width", 0)
            h = info.get("height", 0)
            label = f"Imagem {idx}  ·  {w}×{h} px  ·  ({rect.width:.0f}×{rect.height:.0f} pt)"
            item = QListWidgetItem(label)
            if xref:
                try:
                    extracted = self.doc.extract_image(xref)
                    img_bytes = extracted.get("image", b"")
                    qimg = QImage.fromData(img_bytes)
                    if not qimg.isNull():
                        item.setIcon(QIcon(QPixmap.fromImage(qimg)))
                except Exception:
                    pass
            self.list_widget.addItem(item)
            self.images_info.append({"xref": xref, "rect": rect, "width": w, "height": h, "index": idx})

        if self.images_info:
            self.list_widget.setCurrentRow(0)
        else:
            empty = QListWidgetItem("Nenhuma imagem embutida encontrada nesta página.")
            empty.setFlags(Qt.ItemFlag.NoItemFlags)
            self.list_widget.addItem(empty)

    def _on_selection_changed(self, row: int) -> None:
        has_sel = 0 <= row < len(self.images_info)
        for btn in (self.btn_ocr, self.btn_replace, self.btn_extract, self.btn_delete):
            btn.setEnabled(has_sel)

    def _current_info(self) -> Optional[dict]:
        row = self.list_widget.currentRow()
        if 0 <= row < len(self.images_info):
            return self.images_info[row]
        return None

    def _trigger(self, action: str) -> None:
        info = self._current_info()
        if not info:
            return
        self.selected_action = action
        self.selected_image = info
        self.accept()

    def _on_replace(self) -> None:
        info = self._current_info()
        if not info:
            return
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Selecionar Nova Imagem",
            "",
            "Imagens (*.png *.jpg *.jpeg *.bmp *.webp)",
        )
        if not path:
            return
        self.selected_action = "replace"
        self.selected_image = info
        self.replacement_path = path
        self.accept()

    def _on_extract(self) -> None:
        info = self._current_info()
        if not info:
            return
        xref = info["xref"]
        if not xref:
            QMessageBox.warning(self, "Aviso", "Esta imagem não possui referência extraível direta.")
            return
        extracted = self.doc.extract_image(xref)
        ext = extracted.get("ext", "png")
        dest, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar Imagem",
            f"pagina_{self.page_idx + 1}_imagem_{info['index']}.{ext}",
            f"Imagem {ext.upper()} (*.{ext});;Todos os ficheiros (*)",
        )
        if dest:
            with open(dest, "wb") as f:
                f.write(extracted["image"])
            QMessageBox.information(self, "Imagem Guardada", f"Imagem extraída para:\n{dest}")
