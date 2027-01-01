"""
Componente central de visualização e edição do PDF (com suporte a CRUD de Texto, Anotações, Assinaturas e Borracha)
"""

import sys
sys.modules['pymupdf.layout'] = None

import os
from collections import OrderedDict
from contextlib import contextmanager

import pymupdf
from PyQt6.QtCore import Qt, QRect, QRectF, QPoint, pyqtSignal, QSize
from PyQt6.QtGui import (
    QImage, QPixmap, QPainter, QColor, QPen, QBrush, 
    QCursor
)
from PyQt6.QtWidgets import (
    QWidget, QScrollArea, QMenu, QApplication, QMessageBox, QFileDialog, QLineEdit
)

from dialogs import TextEditDialog
from ocr_engine import apply_ocr_layer_to_page
from text_editing import get_editable_lines, replace_line_text


class InlineLineEditor(QLineEdit):
    """Editor que aparece sobre a própria linha do PDF. Enter aplica, Esc cancela."""

    def __init__(self, canvas, line, page_idx, screen_rect):
        super().__init__(line.text, canvas)
        self.canvas = canvas
        self.line = line
        self.page_idx = page_idx
        self.original_text = line.text

        style = line.main_char
        name = style["font"].lower()
        family = "Arial"
        if style["flags"] & 8 or "courier" in name:
            family = "Courier New"
        elif "calibri" in name:
            family = "Calibri"
        elif "times" in name or (style["flags"] & 4 and "sans" not in name):
            family = "Times New Roman"
        pixels = max(10, round(style["size"] * canvas.viewer.zoom))
        weight = "bold" if style["flags"] & 16 or "bold" in name else "normal"
        self.setStyleSheet(
            "QLineEdit { background: #fcfcfe; color: #161d2b; border: 2px solid #2457d6;"
            f" border-radius: 3px; padding: 0px; margin: 0px; min-height: 0px;"
            f" font-family: '{family}'; font-size: {pixels}px; font-weight: {weight};"
            " selection-background-color: #2457d6; selection-color: #f7f9fc; }"
        )
        self.ensurePolished()
        self._left = int(screen_rect.left()) - 4
        self._height = max(int(screen_rect.height()) + 6, self.fontMetrics().height() + 6)
        self._top = int(screen_rect.center().y() - self._height / 2)
        self._min_width = max(80, int(screen_rect.width()) + 16)
        self.textChanged.connect(self._fit_width)
        self.returnPressed.connect(self.canvas.finish_inline_edit)
        self._fit_width()

    def _fit_width(self):
        wanted = max(self._min_width, self.fontMetrics().horizontalAdvance(self.text()) + 24)
        available = max(80, self.canvas.width() - self._left - 4)
        self.setGeometry(self._left, self._top, min(wanted, available), self._height)

    def event(self, event):
        # Impede que atalhos da janela (ex.: Esc) sejam acionados durante a escrita
        if event.type() == event.Type.ShortcutOverride and event.key() == Qt.Key.Key_Escape:
            event.accept()
            return True
        return super().event(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.canvas.finish_inline_edit(commit=False)
        else:
            super().keyPressEvent(event)

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        # Menu de contexto ou troca de janela não terminam a edição
        if event.reason() not in (
            Qt.FocusReason.PopupFocusReason, Qt.FocusReason.ActiveWindowFocusReason
        ):
            self.canvas.finish_inline_edit()


class PageCanvas(QWidget):
    """
    Widget de desenho da página do PDF com suporte a:
    - Visualização nítida
    - Seleção de texto
    - Adicionar texto (CRUD: Create)
    - Editar texto (CRUD: Update)
    - Apagar texto/anotações e Borracha (CRUD: Delete)
    - Marca-texto (Highlighter)
    - Inserção de assinaturas e carimbos
    """
    def __init__(self, viewer):
        super().__init__()
        self.viewer = viewer
        self.pixmap = None
        self.page_size = QSize(0, 0)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        # Seleção e interação
        self.selecting = False
        self.selection_start = QPoint()
        self.selection_end = QPoint()
        self.selected_text = ""
        self.selected_pdf_rect = None

        # Panning com botão do meio
        self.panning = False
        self.pan_start = QPoint()

        # Edição direta de linhas de texto
        self.hover_line = None
        self.inline_editor = None

    def pdf_to_screen_rect(self, rect):
        """Converte um retângulo do PDF (pontos) para a tela (pixels)"""
        page_x = max(20, (self.width() - self.page_size.width()) // 2)
        scale_x = self.page_size.width() / max(1.0, self.viewer.pdf_page_rect.width)
        scale_y = self.page_size.height() / max(1.0, self.viewer.pdf_page_rect.height)
        return QRectF(
            page_x + rect.x0 * scale_x, 20 + rect.y0 * scale_y,
            rect.width * scale_x, rect.height * scale_y
        )

    def get_line_at_point(self, point):
        """Linha de texto original do PDF sob o cursor"""
        pdf_pt = self.screen_to_pdf_point(point)
        hits = [ln for ln in self.viewer.editable_lines() if ln.rect.contains(pdf_pt)]
        # Linhas apertadas sobrepõem-se: escolhe a de centro mais próximo
        return min(
            hits, default=None,
            key=lambda ln: abs((ln.rect.y0 + ln.rect.y1) / 2 - pdf_pt.y)
            if ln.direction.x else abs((ln.rect.x0 + ln.rect.x1) / 2 - pdf_pt.x)
        )

    def start_inline_edit(self, line):
        self.finish_inline_edit()
        self.hover_line = None
        self.inline_editor = InlineLineEditor(
            self, line, self.viewer.current_page_idx, self.pdf_to_screen_rect(line.rect)
        )
        self.inline_editor.show()
        self.inline_editor.setFocus()
        self.viewer.statusMessage.emit("A editar: Enter aplica, Esc cancela, texto vazio apaga a linha.")
        self.update()

    def finish_inline_edit(self, commit=True):
        """Fecha o editor de linha, aplicando (ou não) o que foi escrito"""
        editor, self.inline_editor = self.inline_editor, None
        if editor is None:
            return
        text = editor.text()
        editor.hide()
        editor.deleteLater()
        self.setFocus()
        if commit and text != editor.original_text:
            self.viewer.edit_line(editor.page_idx, editor.line, text)

    def _edit_at(self, point):
        """Ferramenta Editar Texto: abre o editor adequado ao que está sob o cursor"""
        annot = self.get_annot_at_point(point)
        if annot and annot.type[1] == "FreeText":
            self._on_edit_annot(annot)
            return
        if self.viewer.rotation:
            self.viewer.statusMessage.emit(
                "Reponha a rotação da visualização (Ctrl+Shift+R) para editar o texto."
            )
            return
        line = self.get_line_at_point(point)
        if line:
            self.start_inline_edit(line)
        elif not self.viewer.editable_lines():
            self.viewer.statusMessage.emit(
                "Esta página não tem texto editável (provavelmente é uma imagem digitalizada)."
            )
        else:
            self.viewer.statusMessage.emit("Clique em cima de um texto para o editar.")

    def leaveEvent(self, event):
        if self.hover_line:
            self.hover_line = None
            self.update()
        super().leaveEvent(event)

    def update_pixmap(self, pixmap, page_size):
        self.pixmap = pixmap
        self.page_size = page_size
        self.resize(page_size.width() + 40, page_size.height() + 40)
        self.update()

    def screen_to_pdf_rect(self, screen_rect):
        """Converte coordenadas da tela (pixels) para coordenadas do PDF (pontos)"""
        if not self.viewer.current_page:
            return pymupdf.Rect(0, 0, 0, 0)
        page_x = max(20, (self.width() - self.page_size.width()) // 2)
        page_y = 20
        scale_x = self.viewer.pdf_page_rect.width / max(1.0, self.page_size.width())
        scale_y = self.viewer.pdf_page_rect.height / max(1.0, self.page_size.height())

        pdf_x0 = (screen_rect.left() - page_x) * scale_x
        pdf_y0 = (screen_rect.top() - page_y) * scale_y
        pdf_x1 = (screen_rect.right() - page_x) * scale_x
        pdf_y1 = (screen_rect.bottom() - page_y) * scale_y
        return pymupdf.Rect(pdf_x0, pdf_y0, pdf_x1, pdf_y1)

    def screen_to_pdf_point(self, point):
        """Converte um ponto da tela para coordenadas do PDF"""
        page_x = max(20, (self.width() - self.page_size.width()) // 2)
        page_y = 20
        scale_x = self.viewer.pdf_page_rect.width / max(1.0, self.page_size.width())
        scale_y = self.viewer.pdf_page_rect.height / max(1.0, self.page_size.height())
        return pymupdf.Point((point.x() - page_x) * scale_x, (point.y() - page_y) * scale_y)

    def get_annot_at_point(self, point):
        """Identifica se há uma anotação existente no ponto clicado"""
        if not self.viewer.current_page:
            return None
        pdf_pt = self.screen_to_pdf_point(point)
        for annot in self.viewer.current_page.annots():
            if annot.rect.contains(pdf_pt):
                return annot
        return None

    def get_image_at_point(self, point):
        """Identifica se há uma imagem embutida no ponto clicado."""
        if not self.viewer.current_page:
            return None
        pdf_pt = self.screen_to_pdf_point(point)
        hits = [
            info for info in self.viewer.page_images()
            if info["rect"].contains(pdf_pt)
        ]
        # Quando imagens se sobrepõem, escolhe a de menor área (mais específica)
        return min(hits, default=None, key=lambda info: info["rect"].get_area())

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        # Fundo do canvas ao redor da folha conforme o tema ativo
        if self.viewer.is_dark_theme:
            canvas_bg = QColor(15, 20, 31)
        elif self.viewer.page_filter == "sepia":
            canvas_bg = QColor(229, 220, 200)
        else:
            canvas_bg = QColor(227, 231, 240)
        painter.fillRect(self.rect(), canvas_bg)

        if not self.pixmap:
            return

        # Posição centralizada da folha
        page_x = max(20, (self.width() - self.page_size.width()) // 2)
        page_y = 20
        page_rect = QRect(page_x, page_y, self.page_size.width(), self.page_size.height())

        # Sombra suave e neutra da folha
        shadow_color = QColor(8, 12, 20, 68 if self.viewer.is_dark_theme else 26)
        for i in range(1, 5):
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(shadow_color))
            painter.drawRoundedRect(
                page_rect.adjusted(-i, -i + 1, i + 1, i + 3), 4, 4
            )

        # Base de papel suave (sem branco puro estourado)
        paper_base = QColor(247, 242, 230) if self.viewer.page_filter == "sepia" else QColor(250, 251, 253)
        painter.fillRect(page_rect, paper_base)

        # Desenhar a página renderizada
        painter.drawPixmap(page_rect, self.pixmap)

        # Filtro Sépia se ativado
        if self.viewer.page_filter == "sepia":
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Multiply)
            painter.fillRect(page_rect, QColor(246, 238, 219, 130))
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)

        # Borda nítida de contorno da folha
        if self.viewer.is_dark_theme:
            border_color = QColor(67, 82, 110)
        elif self.viewer.page_filter == "sepia":
            border_color = QColor(168, 149, 120)
        else:
            border_color = QColor(173, 185, 205)
        painter.setPen(QPen(border_color, 1))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(page_rect)

        # Desenhar correspondências de busca ativas
        scale_x = self.page_size.width() / max(1.0, self.viewer.pdf_page_rect.width)
        scale_y = self.page_size.height() / max(1.0, self.viewer.pdf_page_rect.height)

        if self.viewer.search_matches:
            for idx, r in enumerate(self.viewer.search_matches):
                rx = page_x + (r.x0 * scale_x)
                ry = page_y + (r.y0 * scale_y)
                rw = (r.x1 - r.x0) * scale_x
                rh = (r.y1 - r.y0) * scale_y
                match_rect = QRectF(rx, ry, rw, rh)

                is_current = (idx == self.viewer.current_page_match_idx)
                if is_current:
                    painter.setBrush(QBrush(QColor(255, 140, 0, 180)))
                    painter.setPen(QPen(QColor(230, 81, 0), 1.5))
                else:
                    painter.setBrush(QBrush(QColor(255, 235, 59, 130)))
                    painter.setPen(QPen(QColor(251, 192, 45, 180), 1))

                painter.drawRoundedRect(match_rect, 2, 2)

        # Realce da linha que será editada
        if self.hover_line and self.viewer.active_tool == "edit_text":
            painter.setBrush(QBrush(QColor(37, 99, 235, 35)))
            painter.setPen(QPen(QColor(37, 99, 235), 1))
            painter.drawRect(self.pdf_to_screen_rect(self.hover_line.rect).adjusted(-2, -1, 2, 1))

        # Desenhar retângulo de seleção ou borracha
        if self.selecting and not self.selection_start.isNull() and not self.selection_end.isNull():
            sel_rect = QRect(self.selection_start, self.selection_end).normalized()
            if self.viewer.active_tool == "eraser":
                # Borracha: visual vermelho com tracejado
                painter.setBrush(QBrush(QColor(239, 68, 68, 60)))
                painter.setPen(QPen(QColor(220, 38, 38), 1.5, Qt.PenStyle.DashLine))
                painter.drawRect(sel_rect)
            elif self.viewer.active_tool == "highlight":
                # Marca-texto: visual amarelo
                painter.setBrush(QBrush(QColor(253, 224, 71, 110)))
                painter.setPen(QPen(QColor(234, 179, 8), 1.5, Qt.PenStyle.SolidLine))
                painter.drawRect(sel_rect)
            else:
                # Seleção normal de texto: visual azul
                painter.setBrush(QBrush(QColor(66, 133, 244, 75)))
                painter.setPen(QPen(QColor(26, 115, 232), 1, Qt.PenStyle.DashLine))
                painter.drawRect(sel_rect)

    def mousePressEvent(self, event):
        if not self.viewer.doc:
            return

        if event.button() == Qt.MouseButton.LeftButton:
            page_x = max(20, (self.width() - self.page_size.width()) // 2)
            page_rect = QRect(page_x, 20, self.page_size.width(), self.page_size.height())

            if not page_rect.contains(event.pos()):
                return

            # Ferramenta: Editar texto existente (CRUD: Update)
            if self.viewer.active_tool == "edit_text":
                self._edit_at(event.pos())
                return

            # Ferramenta: Adicionar Novo Texto (CRUD: Create)
            if self.viewer.active_tool == "add_text":
                pdf_pt = self.screen_to_pdf_point(event.pos())
                dlg = TextEditDialog(parent=self)
                if dlg.exec() == TextEditDialog.DialogCode.Accepted:
                    text, size, color, fill = dlg.get_data()
                    self.viewer.add_text_at(pdf_pt, text, size, color, fill)
                return

            # Ferramenta: Inserir Assinatura / Imagem
            if self.viewer.active_tool == "insert_image":
                pdf_pt = self.screen_to_pdf_point(event.pos())
                img_path, _ = QFileDialog.getOpenFileName(
                    self, "Selecionar Imagem da Assinatura / Carimbo", "", 
                    "Imagens (*.png *.jpg *.jpeg *.bmp)"
                )
                if img_path:
                    self.viewer.insert_image_at(pdf_pt, img_path)
                return

            # Demais ferramentas iniciam arrasto/seleção
            self.selecting = True
            self.selection_start = event.pos()
            self.selection_end = event.pos()
            self.selected_text = ""
            self.selected_pdf_rect = None
            self.update()

        elif event.button() == Qt.MouseButton.MiddleButton:
            self.panning = True
            self.pan_start = event.pos()
            self.setCursor(QCursor(Qt.CursorShape.ClosedHandCursor))

    def mouseMoveEvent(self, event):
        if self.selecting:
            self.selection_end = event.pos()
            self.update()
        elif self.panning:
            delta = event.pos() - self.pan_start
            h_bar = self.viewer.horizontalScrollBar()
            v_bar = self.viewer.verticalScrollBar()
            h_bar.setValue(h_bar.value() - delta.x())
            v_bar.setValue(v_bar.value() - delta.y())
        else:
            page_x = max(20, (self.width() - self.page_size.width()) // 2)
            page_rect = QRect(page_x, 20, self.page_size.width(), self.page_size.height())
            if self.viewer.active_tool == "edit_text" and not self.viewer.rotation:
                line = self.get_line_at_point(event.pos()) if page_rect.contains(event.pos()) else None
                if line is not self.hover_line:
                    self.hover_line = line
                    self.update()

            if page_rect.contains(event.pos()):
                if self.viewer.active_tool == "eraser":
                    self.setCursor(QCursor(Qt.CursorShape.CrossCursor))
                elif self.viewer.active_tool == "add_text":
                    self.setCursor(QCursor(Qt.CursorShape.IBeamCursor))
                elif self.viewer.active_tool == "insert_image":
                    self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
                elif self.viewer.active_tool == "highlight":
                    self.setCursor(QCursor(Qt.CursorShape.CrossCursor))
                else:
                    self.setCursor(QCursor(Qt.CursorShape.IBeamCursor))
            else:
                self.setCursor(QCursor(Qt.CursorShape.ArrowCursor))

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.selecting:
            self.selecting = False
            sel_rect = QRect(self.selection_start, self.selection_end).normalized()
            
            # Se foi apenas um clique acidental, ignora
            if sel_rect.width() > 4 and sel_rect.height() > 4:
                pdf_rect = self.screen_to_pdf_rect(sel_rect)
                self.selected_pdf_rect = pdf_rect

                if self.viewer.active_tool == "eraser":
                    # Borracha / Apagar Conteúdo (CRUD: Delete)
                    reply = QMessageBox.question(
                        self, "Confirmar Apagar", 
                        "Deseja realmente apagar/ocultar o conteúdo desta área?",
                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                    )
                    if reply == QMessageBox.StandardButton.Yes:
                        self.viewer.redact_rect(pdf_rect)

                elif self.viewer.active_tool == "highlight":
                    # Marca-texto na área selecionada
                    self.viewer.add_highlight_rect(pdf_rect)

                else:
                    # Seleção de texto comum
                    self.extract_selected_text()

            self.update()

        elif event.button() == Qt.MouseButton.MiddleButton:
            self.panning = False
            self.setCursor(QCursor(Qt.CursorShape.ArrowCursor))

    def extract_selected_text(self):
        """Extrai o texto contido no retângulo de seleção do mouse"""
        if not self.viewer.current_page or not self.selected_pdf_rect:
            return
        try:
            self.selected_text = self.viewer.current_page.get_textbox(self.selected_pdf_rect).strip()
            if self.selected_text:
                self.viewer.selectionChanged.emit(self.selected_text)
        except Exception:
            self.selected_text = ""

    def contextMenuEvent(self, event):
        if not self.viewer.doc:
            return

        menu = QMenu(self)
        clicked_annot = self.get_annot_at_point(event.pos())
        pdf_pt = self.screen_to_pdf_point(event.pos())

        # 1. Se clicou em cima de uma anotação existente (CRUD: Update e Delete)
        if clicked_annot:
            annot_type = clicked_annot.type[1]  # Ex: 'FreeText', 'Highlight', etc.
            if annot_type == "FreeText":
                edit_act = menu.addAction("✏️ Editar este Texto...")
                edit_act.triggered.connect(lambda: self._on_edit_annot(clicked_annot))

                del_act = menu.addAction("🗑️ Apagar este Texto")
                del_act.triggered.connect(lambda: self._on_delete_annot(clicked_annot))
                menu.addSeparator()
            else:
                del_act = menu.addAction("🗑️ Remover Anotação / Marcação")
                del_act.triggered.connect(lambda: self._on_delete_annot(clicked_annot))
                menu.addSeparator()

        # 2. Se há texto selecionado pelo usuário
        if self.selected_text:
            copy_action = menu.addAction("📋 Copiar Texto Selecionado")
            copy_action.triggered.connect(self.copy_to_clipboard)

            highlight_action = menu.addAction("🖍️ Destacar com Marca-Texto")
            highlight_action.triggered.connect(self._on_highlight_selection)

            replace_action = menu.addAction("✏️ Substituir Texto Selecionado...")
            replace_action.triggered.connect(self._on_replace_selection)

            erase_action = menu.addAction("🧹 Apagar Texto Selecionado (Borracha)")
            erase_action.triggered.connect(self._on_erase_selection)

            menu.addSeparator()

        # 3. Se clicou em cima de uma imagem embutida
        clicked_image = None if clicked_annot else self.get_image_at_point(event.pos())
        if clicked_image:
            ocr_img_act = menu.addAction("🔎 Converter Imagem em Texto (OCR)...")
            ocr_img_act.triggered.connect(lambda: self.viewer.ocrImageRequested.emit(clicked_image))

            replace_img_act = menu.addAction("🔄 Substituir esta Imagem...")
            replace_img_act.triggered.connect(lambda: self._on_replace_image(clicked_image))

            extract_img_act = menu.addAction("💾 Extrair / Guardar Imagem...")
            extract_img_act.triggered.connect(lambda: self._on_extract_image(clicked_image))

            del_img_act = menu.addAction("🗑️ Remover esta Imagem")
            del_img_act.triggered.connect(lambda: self._on_delete_image(clicked_image))
            menu.addSeparator()

        # 4. Ações no local clicado
        line = None if self.viewer.rotation or clicked_annot else self.get_line_at_point(event.pos())
        if line:
            edit_line_act = menu.addAction("✏️ Editar esta Linha de Texto")
            edit_line_act.triggered.connect(lambda: self.start_inline_edit(line))

        add_text_act = menu.addAction("✍️ Adicionar Texto Aqui...")
        add_text_act.triggered.connect(lambda: self._on_add_text_here(pdf_pt))

        insert_img_act = menu.addAction("✒️ Inserir Assinatura / Imagem Aqui...")
        insert_img_act.triggered.connect(lambda: self._on_insert_image_here(pdf_pt))

        ocr_page_act = menu.addAction("🔎 Reconhecer Texto (OCR) nesta Página...")
        ocr_page_act.triggered.connect(lambda: self.viewer.ocrPageRequested.emit(self.viewer.current_page_idx))

        menu.addSeparator()
        zoom_in_action = menu.addAction("➕ Mais Zoom")
        zoom_in_action.triggered.connect(self.viewer.zoom_in)
        zoom_out_action = menu.addAction("➖ Menos Zoom")
        zoom_out_action.triggered.connect(self.viewer.zoom_out)

        menu.exec(event.globalPos())

    def _on_edit_annot(self, annot):
        """CRUD: Update de anotação FreeText existente"""
        current_text = annot.info.get("content", "")
        size, color_name, fill_name = self.viewer.annot_text_style(annot)
        dlg = TextEditDialog(
            initial_text=current_text, initial_size=size, initial_color=color_name,
            initial_fill=fill_name, is_edit=True, parent=self
        )
        if dlg.exec() == TextEditDialog.DialogCode.Accepted:
            new_text, size, color, fill = dlg.get_data()
            self.viewer.edit_annot_text(annot, new_text, size, color, fill)

    def _on_delete_annot(self, annot):
        """CRUD: Delete de anotação"""
        self.viewer.delete_annot(annot)

    def _on_highlight_selection(self):
        if self.selected_pdf_rect:
            self.viewer.add_highlight_rect(self.selected_pdf_rect)

    def _on_replace_selection(self):
        """CRUD: Substitui texto original selecionado (Apaga antigo e escreve novo)"""
        if not self.selected_pdf_rect:
            return
        dlg = TextEditDialog(initial_text=self.selected_text, is_edit=True, parent=self)
        if dlg.exec() == TextEditDialog.DialogCode.Accepted:
            new_text, size, color, fill = dlg.get_data()
            self.viewer.replace_text(self.selected_pdf_rect, new_text, size, color, fill)

    def _on_erase_selection(self):
        """CRUD: Apaga o texto original selecionado"""
        if self.selected_pdf_rect:
            self.viewer.redact_rect(self.selected_pdf_rect)

    def _on_add_text_here(self, pdf_pt):
        dlg = TextEditDialog(parent=self)
        if dlg.exec() == TextEditDialog.DialogCode.Accepted:
            text, size, color, fill = dlg.get_data()
            self.viewer.add_text_at(pdf_pt, text, size, color, fill)

    def _on_insert_image_here(self, pdf_pt):
        img_path, _ = QFileDialog.getOpenFileName(
            self, "Selecionar Imagem da Assinatura / Carimbo", "", 
            "Imagens (*.png *.jpg *.jpeg *.bmp *.webp)"
        )
        if img_path:
            self.viewer.insert_image_at(pdf_pt, img_path)

    def _on_replace_image(self, image_info):
        img_path, _ = QFileDialog.getOpenFileName(
            self, "Selecionar Nova Imagem", "",
            "Imagens (*.png *.jpg *.jpeg *.bmp *.webp)"
        )
        if img_path:
            self.viewer.replace_image_in_rect(image_info["rect"], img_path)

    def _on_extract_image(self, image_info):
        xref = image_info.get("xref", 0)
        if not xref:
            QMessageBox.warning(self, "Aviso", "Esta imagem não possui referência extraível direta.")
            return
        extracted = self.viewer.doc.extract_image(xref)
        ext = extracted.get("ext", "png")
        dest, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar Imagem",
            f"pagina_{self.viewer.current_page_idx + 1}_imagem.{ext}",
            f"Imagem {ext.upper()} (*.{ext});;Todos os ficheiros (*)",
        )
        if dest:
            with open(dest, "wb") as f:
                f.write(extracted["image"])
            self.viewer.statusMessage.emit(f"Imagem extraída para '{os.path.basename(dest)}'.")

    def _on_delete_image(self, image_info):
        reply = QMessageBox.question(
            self,
            "Remover Imagem",
            "Deseja remover esta imagem da página? (Pode desfazer com Ctrl+Z.)",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.viewer.delete_image_in_rect(image_info["rect"])

    def copy_to_clipboard(self):
        if self.selected_text:
            QApplication.clipboard().setText(self.selected_text)
            self.viewer.statusMessage.emit("Texto copiado para a área de transferência!")

    def copy_all_page_text(self):
        if self.viewer.current_page:
            text = self.viewer.current_page.get_text()
            QApplication.clipboard().setText(text)
            self.viewer.statusMessage.emit("Texto de toda a página copiado!")


class PDFViewer(QScrollArea):
    """
    Área de rolagem principal que gerencia o zoom, rotação, renderização e ferramentas de edição
    """
    pageChanged = pyqtSignal(int, int)
    zoomChanged = pyqtSignal(float)
    statusMessage = pyqtSignal(str)
    selectionChanged = pyqtSignal(str)
    documentLoaded = pyqtSignal(int)
    documentModified = pyqtSignal()  # Notifica que o documento foi alterado
    aboutToModify = pyqtSignal()     # Emitido antes de mexer no documento
    documentReplaced = pyqtSignal()  # self.doc passou a ser outro objeto (desfazer/refazer)
    ocrImageRequested = pyqtSignal(dict)
    ocrPageRequested = pyqtSignal(int)

    MAX_UNDO_STEPS = 50
    MAX_UNDO_BYTES = 300 * 1024 * 1024
    MAX_CACHE_PAGES = 16

    def __init__(self, parent=None):
        super().__init__(parent)
        self.doc = None
        self.current_page_idx = 0
        self.total_pages = 0
        self.zoom = 1.0
        self.fit_mode = None
        self.rotation = 0
        self.is_dark_theme = False
        self.page_filter = "normal"  # "normal", "sepia", "invert"
        self.active_tool = "select"  # "select", "add_text", "eraser", "highlight", "insert_image", "edit_text"

        self.current_page = None
        self.pdf_page_rect = pymupdf.Rect(0, 0, 100, 100)
        self.search_matches = []
        self.current_page_match_idx = -1
        self._lines_cache = None
        self._images_cache = None
        self._render_cache = OrderedDict()  # (page_idx, zoom, rot, filter, dpr) -> (QPixmap, QSize)

        # Histórico: cada entrada guarda o documento completo de um momento
        self._undo_stack = []
        self._redo_stack = []
        self._state_id = 0        # identifica o conteúdo atual
        self._last_state_id = 0
        self._saved_state_id = 0  # conteúdo que está gravado no disco
        self.last_changed_page = 0

        self.canvas = PageCanvas(self)
        self.setWidget(self.canvas)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setWidgetResizable(False)
        self.setStyleSheet("border: none; background-color: #e3e7f0;")

    def set_tool(self, tool_name):
        self.canvas.finish_inline_edit()
        self.active_tool = tool_name
        self.canvas.hover_line = None
        self.statusMessage.emit(f"Ferramenta ativa: {tool_name}")
        self.canvas.update()

    def clear_render_cache(self):
        """Limpa o cache LRU de páginas renderizadas (chamar após alterações)."""
        self._render_cache.clear()
        self._images_cache = None

    def load_document(self, doc):
        self.doc = doc
        self.total_pages = len(doc)
        self.current_page_idx = 0
        self.rotation = 0
        self.search_matches = []
        self.current_page_match_idx = -1
        self.clear_render_cache()

        self.documentLoaded.emit(self.total_pages)
        self.render_current_page()

    # --- Desfazer / Refazer ---

    @contextmanager
    def _undoable(self, label, page_idx=None):
        """Regista a alteração feita no bloco. Se falhar, repõe o documento como estava."""
        self.canvas.finish_inline_edit()
        self.aboutToModify.emit()
        page = self.current_page_idx if page_idx is None else page_idx
        before = self.doc.tobytes() if len(self.doc) else None
        try:
            yield
        except Exception:
            if before is not None:
                self._swap_document(before, self.current_page_idx)
            raise

        self.last_changed_page = page
        self.clear_render_cache()
        if before is not None:
            self._undo_stack.append(
                {"label": label, "data": before, "page": page, "state": self._state_id}
            )
        self._redo_stack.clear()
        self._last_state_id += 1
        self._state_id = self._last_state_id

        while len(self._undo_stack) > 1 and (
            len(self._undo_stack) > self.MAX_UNDO_STEPS
            or sum(len(e["data"]) for e in self._undo_stack) > self.MAX_UNDO_BYTES
        ):
            self._undo_stack.pop(0)

    def _swap_document(self, data, page_idx):
        old_doc = self.doc
        self.current_page = None
        self._lines_cache = None
        self.clear_render_cache()
        self.doc = pymupdf.open(stream=data, filetype="pdf")
        self.total_pages = len(self.doc)
        self.current_page_idx = max(0, min(page_idx, self.total_pages - 1))
        self.search_matches = []
        self.current_page_match_idx = -1
        self.canvas.hover_line = None
        self.canvas.selected_text = ""
        self.canvas.selected_pdf_rect = None
        self.documentReplaced.emit()
        old_doc.close()
        self.render_current_page()

    def _travel(self, source, target, verb):
        self.canvas.finish_inline_edit()
        if not self.doc or not source:
            return False
        self.aboutToModify.emit()
        entry = source.pop()
        target.append({
            "label": entry["label"], "data": self.doc.tobytes(),
            "page": entry["page"], "state": self._state_id
        })
        self._state_id = entry["state"]
        self.last_changed_page = entry["page"]
        self._swap_document(entry["data"], entry["page"])
        self.documentModified.emit()
        self.statusMessage.emit(f"{verb}: {entry['label']}")
        return True

    def undo(self):
        return self._travel(self._undo_stack, self._redo_stack, "Desfeito")

    def redo(self):
        return self._travel(self._redo_stack, self._undo_stack, "Refeito")

    @property
    def undo_label(self):
        return self._undo_stack[-1]["label"] if self._undo_stack else None

    @property
    def redo_label(self):
        return self._redo_stack[-1]["label"] if self._redo_stack else None

    @property
    def has_unsaved_changes(self):
        return self._state_id != self._saved_state_id

    def mark_saved(self):
        self._saved_state_id = self._state_id

    def mark_never_saved(self):
        self._saved_state_id = None

    def compact_bytes(self):
        """
        PDF final, limpo e comprimido. A limpeza é feita numa cópia porque
        renumera os objetos internos e estragaria o documento ainda aberto.
        """
        with pymupdf.open(stream=self.doc.tobytes(), filetype="pdf") as clone:
            return clone.tobytes(garbage=3, deflate=True)

    # --- Edição direta do texto original ---

    def editable_lines(self):
        """Linhas de texto da página atual (calculadas só quando são precisas)"""
        if self._lines_cache is None:
            try:
                self._lines_cache = get_editable_lines(self.current_page) if self.current_page else []
            except Exception:
                self._lines_cache = []
        return self._lines_cache

    def page_images(self):
        """Imagens embutidas na página atual (xref, rect, width, height)."""
        if self._images_cache is None:
            items = []
            if self.current_page:
                try:
                    for idx, info in enumerate(self.current_page.get_image_info(xrefs=True), start=1):
                        bbox = info.get("bbox")
                        if not bbox:
                            continue
                        items.append({
                            "index": idx,
                            "xref": info.get("xref", 0),
                            "rect": pymupdf.Rect(bbox),
                            "width": int(info.get("width", 0)),
                            "height": int(info.get("height", 0)),
                        })
                except Exception:
                    pass
            self._images_cache = items
        return self._images_cache

    def render_page_for_ocr(self, page_idx, pdf_rect=None, dpi=220):
        """Renderiza uma página (ou região específica) como PNG em memória para OCR."""
        if not self.doc or page_idx < 0 or page_idx >= self.total_pages:
            return b"", (0, 0), pymupdf.Rect(0, 0, 0, 0)
        page = self.doc.load_page(page_idx)
        target_rect = pymupdf.Rect(pdf_rect) if pdf_rect is not None else page.rect
        scale = dpi / 72.0
        pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=target_rect, alpha=False)
        return pix.tobytes("png"), (pix.width, pix.height), target_rect

    def extract_image_bytes(self, image_info, page_idx=None, dpi=220):
        """Extrai bytes de uma imagem embutida (ou renderiza a sua região caso sem xref)."""
        xref = image_info.get("xref", 0)
        if self.doc and xref:
            try:
                extracted = self.doc.extract_image(xref)
                return (
                    extracted["image"],
                    extracted.get("ext", "png"),
                    (int(extracted.get("width", 0)), int(extracted.get("height", 0))),
                )
            except Exception:
                pass
        p_idx = self.current_page_idx if page_idx is None else page_idx
        png_bytes, size, _ = self.render_page_for_ocr(p_idx, pdf_rect=image_info["rect"], dpi=dpi)
        return png_bytes, "png", size

    def replace_image_in_rect(self, pdf_rect, img_path):
        """Substitui uma imagem existente no mesmo retângulo (suporta Ctrl+Z)."""
        if not self.current_page or not os.path.exists(img_path):
            return False
        rect = pymupdf.Rect(pdf_rect)
        try:
            with self._undoable("substituir imagem"):
                self.current_page.add_redact_annot(rect, fill=(1, 1, 1))
                self.current_page.apply_redactions()
                self.current_page.insert_image(rect, filename=img_path, keep_proportion=True)
        except Exception as e:
            QMessageBox.critical(self, "Erro ao Substituir Imagem", f"Não foi possível substituir a imagem:\n{e}")
            return False
        self.documentModified.emit()
        self.render_current_page()
        self.statusMessage.emit("Imagem substituída com sucesso!")
        return True

    def delete_image_in_rect(self, pdf_rect):
        """Remove uma imagem embutida da página atual (suporta Ctrl+Z)."""
        if not self.current_page:
            return False
        rect = pymupdf.Rect(pdf_rect)
        with self._undoable("remover imagem"):
            self.current_page.add_redact_annot(rect, fill=(1, 1, 1))
            self.current_page.apply_redactions()
        self.documentModified.emit()
        self.render_current_page()
        self.statusMessage.emit("Imagem removida!")
        return True

    def apply_ocr_text_layer(self, page_idx, ocr_result, target_rect, dpi_size=None):
        """Adiciona uma camada de texto invisível pesquisável (OCR) à página."""
        if not self.doc or page_idx < 0 or page_idx >= self.total_pages:
            return 0
        with self._undoable("aplicar camada OCR", page_idx):
            page = self.doc.load_page(page_idx)
            count = apply_ocr_layer_to_page(page, ocr_result, target_rect, dpi_size=dpi_size)
        self.documentModified.emit()
        self.render_current_page()
        self.statusMessage.emit(f"Camada OCR aplicada ({count} linha(s) pesquisável(is)).")
        return count

    def replace_area_with_ocr_text(self, page_idx, pdf_rect, text, fontsize=11, text_color=(0, 0, 0), fill_color=(1, 1, 1)):
        """Apaga a imagem da área e insere o texto reconhecido como caixa editável."""
        if not self.doc or page_idx < 0 or page_idx >= self.total_pages:
            return False
        rect = pymupdf.Rect(pdf_rect)
        with self._undoable("converter imagem em texto (OCR)", page_idx):
            page = self.doc.load_page(page_idx)
            page.add_redact_annot(rect, fill=fill_color if fill_color is not None else (1, 1, 1))
            page.apply_redactions()
            annot = page.add_freetext_annot(
                rect, text, fontsize=fontsize, text_color=text_color, fill_color=fill_color
            )
            annot.update()
        self.documentModified.emit()
        self.render_current_page()
        self.statusMessage.emit("Área convertida em texto editável!")
        return True

    def edit_line(self, page_idx, line, new_text):
        """CRUD: Update - Altera uma linha do texto original mantendo o estilo"""
        try:
            with self._undoable("editar texto", page_idx):
                fits = replace_line_text(self.doc.load_page(page_idx), line, new_text)
        except Exception as e:
            QMessageBox.warning(self, "Não foi possível editar", f"O texto não foi alterado:\n{e}")
            return
        self.documentModified.emit()
        self.render_current_page()
        self.statusMessage.emit(
            "Texto alterado!" if fits
            else "Texto alterado, mas passa da margem da página. Encurte-o ou use Ctrl+Z."
        )

    # --- Operações CRUD de Edição de PDF ---

    @staticmethod
    def _text_box_size(text, fontsize):
        lines = text.split("\n")
        width = max(120.0, max(len(l) for l in lines) * fontsize * 0.6 + 20)
        height = max(35.0, len(lines) * fontsize * 1.4 + 15)
        return width, height

    def annot_text_style(self, annot):
        """Tamanho, nome da cor e nome do fundo de uma caixa de texto existente"""
        size, color = 12, (0.0, 0.0, 0.0)
        tokens = self.doc.xref_get_key(annot.xref, "DA")[1].split()
        try:
            if "Tf" in tokens:
                size = float(tokens[tokens.index("Tf") - 1]) or 12
            if "rg" in tokens:
                i = tokens.index("rg")
                color = tuple(float(t) for t in tokens[i - 3:i])
        except ValueError:
            pass

        def closest(options, value, default):
            if not value or len(value) != 3:
                return default
            colors = {name: rgb for name, rgb in options.items() if rgb}
            return min(colors, key=lambda n: sum((a - b) ** 2 for a, b in zip(colors[n], value)))

        fill = annot.colors.get("fill")
        return (
            size,
            closest(TextEditDialog.COLOR_MAP, color, "Preto"),
            closest(TextEditDialog.FILL_MAP, fill, "Transparente"),
        )

    def add_text_at(self, pdf_point, text, fontsize=12, text_color=(0, 0, 0), fill_color=None):
        """CRUD: Create - Adiciona caixa de texto interativa no PDF"""
        if not self.current_page:
            return

        width, height = self._text_box_size(text, fontsize)
        rect = pymupdf.Rect(pdf_point.x, pdf_point.y, pdf_point.x + width, pdf_point.y + height)

        with self._undoable("adicionar texto"):
            annot = self.current_page.add_freetext_annot(
                rect, text, fontsize=fontsize, text_color=text_color, fill_color=fill_color
            )
            annot.update()

        self.documentModified.emit()
        self.render_current_page()
        self.statusMessage.emit("Texto adicionado com sucesso!")

    def edit_annot_text(self, annot, new_text, fontsize=12, text_color=(0, 0, 0), fill_color=None):
        """CRUD: Update - Altera conteúdo e aparência de anotação de texto existente"""
        if not self.current_page:
            return

        with self._undoable("editar caixa de texto"):
            width, height = self._text_box_size(new_text, fontsize)
            rect = annot.rect
            annot.set_info(content=new_text)
            annot.set_rect(pymupdf.Rect(
                rect.x0, rect.y0, max(rect.x1, rect.x0 + width), max(rect.y1, rect.y0 + height)
            ))
            annot.update(fontsize=fontsize, text_color=text_color, fill_color=fill_color)

        self.documentModified.emit()
        self.render_current_page()
        self.statusMessage.emit("Texto atualizado com sucesso!")

    def delete_annot(self, annot):
        """CRUD: Delete - Exclui anotação selecionada"""
        if not self.current_page:
            return
        with self._undoable("apagar anotação"):
            self.current_page.delete_annot(annot)
        self.documentModified.emit()
        self.render_current_page()
        self.statusMessage.emit("Anotação apagada!")

    def redact_rect(self, pdf_rect, fill=(1, 1, 1)):
        """CRUD: Delete - Apaga/Oculta qualquer conteúdo original do PDF (Borracha)"""
        if not self.current_page:
            return
        with self._undoable("apagar área"):
            self.current_page.add_redact_annot(pdf_rect, fill=fill)
            self.current_page.apply_redactions()

        self.documentModified.emit()
        self.render_current_page()
        self.statusMessage.emit("Área apagada com sucesso!")

    def replace_text(self, pdf_rect, new_text, fontsize=12, text_color=(0, 0, 0), fill_color=None):
        """CRUD: Update - Apaga o texto original no local e insere o novo texto"""
        if not self.current_page:
            return
        with self._undoable("substituir texto"):
            # 1. Apaga o texto anterior com fundo branco
            self.current_page.add_redact_annot(pdf_rect, fill=(1, 1, 1))
            self.current_page.apply_redactions()

            # 2. Adiciona o novo texto no mesmo retângulo
            rect = pymupdf.Rect(pdf_rect.x0, pdf_rect.y0, pdf_rect.x1, pdf_rect.y1)
            if rect.height < fontsize * 1.5:
                rect.y1 = rect.y0 + (fontsize * 1.5)
            if rect.width < len(new_text) * fontsize * 0.6:
                rect.x1 = rect.x0 + (len(new_text) * fontsize * 0.6)

            annot = self.current_page.add_freetext_annot(
                rect, new_text, fontsize=fontsize, text_color=text_color, fill_color=fill_color
            )
            annot.update()

        self.documentModified.emit()
        self.render_current_page()
        self.statusMessage.emit("Texto substituído com sucesso!")

    def add_highlight_rect(self, pdf_rect, color=(1, 1, 0)):
        """Marca-texto (Highlighter)"""
        if not self.current_page:
            return
        with self._undoable("marca-texto"):
            annot = self.current_page.add_highlight_annot(pdf_rect)
            annot.set_colors(stroke=color)
            annot.update()

        self.documentModified.emit()
        self.render_current_page()
        self.statusMessage.emit("Texto destacado!")

    def insert_image_at(self, pdf_point, img_path, width=150):
        """Insere assinatura ou imagem no local indicado"""
        if not self.current_page or not os.path.exists(img_path):
            return

        try:
            # Obtém proporções da imagem
            pix = pymupdf.Pixmap(img_path)
            aspect = pix.height / max(1.0, pix.width)
            height = width * aspect
            pix = None

            rect = pymupdf.Rect(pdf_point.x, pdf_point.y, pdf_point.x + width, pdf_point.y + height)
            with self._undoable("inserir imagem"):
                self.current_page.insert_image(rect, filename=img_path)

            self.documentModified.emit()
            self.render_current_page()
            self.statusMessage.emit("Assinatura/Imagem inserida com sucesso!")
        except Exception as e:
            QMessageBox.critical(self, "Erro ao Inserir Imagem", f"Não foi possível inserir a imagem:\n{e}")

    def delete_specific_page(self, page_idx):
        """Exclui a página especificada do documento"""
        if not self.doc or self.total_pages <= 1:
            QMessageBox.warning(self, "Aviso", "O documento precisa ter pelo menos uma página.")
            return False

        if 0 <= page_idx < self.total_pages:
            with self._undoable("excluir página", page_idx):
                self.doc.delete_page(page_idx)
            self.total_pages = len(self.doc)
            if self.current_page_idx >= self.total_pages:
                self.current_page_idx = max(0, self.total_pages - 1)
            elif self.current_page_idx > page_idx:
                self.current_page_idx -= 1

            self.documentModified.emit()
            self.render_current_page()
            self.statusMessage.emit(f"Página {page_idx + 1} excluída. Total restante: {self.total_pages} página(s).")
            return True
        return False

    def delete_current_page(self):
        """Gerenciamento de Páginas: Exclui a página ativa"""
        return self.delete_specific_page(self.current_page_idx)

    def rotate_specific_page_permanent(self, page_idx, degrees=90):
        """Gira e grava a nova orientação permanentemente para uma página específica"""
        if not self.doc or page_idx < 0 or page_idx >= self.total_pages:
            return False
        target_page = self.doc.load_page(page_idx)
        new_rot = (target_page.rotation + degrees) % 360
        with self._undoable("girar página", page_idx):
            target_page.set_rotation(new_rot)
        self.documentModified.emit()
        self.render_current_page()
        self.statusMessage.emit(f"Página {page_idx + 1} girada permanentemente para {new_rot}°.")
        return True

    def rotate_page_permanent(self, degrees=90):
        """Gira e grava a nova orientação permanentemente no PDF"""
        self.rotate_specific_page_permanent(self.current_page_idx, degrees)

    def export_page_as_pdf(self, page_idx, output_path):
        """Exporta uma página específica como um novo arquivo PDF"""
        return self.export_pages_as_pdf([page_idx], output_path)

    def export_pages_as_pdf(self, page_indices, output_path):
        """Exporta um conjunto de páginas para um único arquivo PDF consolidado"""
        if not self.doc or not page_indices:
            return False
        try:
            new_doc = pymupdf.open()
            for pno in page_indices:
                if 0 <= pno < self.total_pages:
                    new_doc.insert_pdf(self.doc, from_page=pno, to_page=pno)
            new_doc.save(output_path, garbage=3, deflate=True)
            new_doc.close()
            return True
        except Exception as e:
            QMessageBox.critical(self, "Erro ao Exportar PDF", f"Falha ao exportar páginas para PDF:\n{e}")
            return False

    def split_pages_to_folder(self, page_indices, dest_dir, base_name="pagina"):
        """Salva cada página selecionada como um arquivo individual em uma pasta"""
        if not self.doc or not page_indices:
            return 0
        count = 0
        try:
            for pno in page_indices:
                if 0 <= pno < self.total_pages:
                    out_path = os.path.join(dest_dir, f"{base_name}_pag_{pno + 1:03d}.pdf")
                    new_doc = pymupdf.open()
                    new_doc.insert_pdf(self.doc, from_page=pno, to_page=pno)
                    new_doc.save(out_path, garbage=3, deflate=True)
                    new_doc.close()
                    count += 1
            return count
        except Exception as e:
            QMessageBox.critical(self, "Erro ao Separar Páginas", f"Falha ao separar páginas individuais:\n{e}")
            return count

    def export_page_as_image(self, page_idx, output_path, dpi=200):
        """Renderiza e salva uma página como arquivo de imagem"""
        if not self.doc or page_idx < 0 or page_idx >= self.total_pages:
            return False
        try:
            page = self.doc.load_page(page_idx)
            scale = dpi / 72.0
            matrix = pymupdf.Matrix(scale, scale)
            pix = page.get_pixmap(matrix=matrix, alpha=False)
            pix.save(output_path)
            return True
        except Exception as e:
            QMessageBox.critical(self, "Erro ao Exportar Imagem", f"Falha ao exportar imagem da página:\n{e}")
            return False

    def export_pages_as_images(self, page_indices, dest_dir, base_name="pagina", img_format="png", dpi=200):
        """Renderiza e salva múltiplas páginas como arquivos de imagem em uma pasta"""
        if not self.doc or not page_indices:
            return 0
        count = 0
        scale = dpi / 72.0
        matrix = pymupdf.Matrix(scale, scale)
        try:
            for pno in page_indices:
                if 0 <= pno < self.total_pages:
                    out_path = os.path.join(dest_dir, f"{base_name}_pag_{pno + 1:03d}.{img_format}")
                    page = self.doc.load_page(pno)
                    pix = page.get_pixmap(matrix=matrix, alpha=False)
                    pix.save(out_path)
                    count += 1
            return count
        except Exception as e:
            QMessageBox.critical(self, "Erro ao Exportar Imagens", f"Falha ao exportar imagens:\n{e}")
            return count

    def insert_pdf_pages(self, src_pdf_path, insert_at_idx, pages_to_insert=None):
        """Importa e insere páginas de outro arquivo PDF no documento ativo"""
        if not os.path.exists(src_pdf_path):
            return False
        if not self.doc:
            self.doc = pymupdf.open()
            self.total_pages = 0

        try:
            src_doc = pymupdf.open(src_pdf_path)
            src_len = len(src_doc)
            if src_len == 0:
                src_doc.close()
                return False

            insert_pos = max(0, min(insert_at_idx, self.total_pages))
            with self._undoable("importar páginas", insert_pos):
                if pages_to_insert is None:
                    self.doc.insert_pdf(src_doc, from_page=0, to_page=src_len - 1, start_at=insert_pos)
                else:
                    cur_pos = insert_pos
                    for pno in pages_to_insert:
                        if 0 <= pno < src_len:
                            self.doc.insert_pdf(src_doc, from_page=pno, to_page=pno, start_at=cur_pos)
                            cur_pos += 1

            src_doc.close()
            self.total_pages = len(self.doc)
            self.current_page_idx = insert_pos
            self.documentModified.emit()
            self.render_current_page()
            self.statusMessage.emit(f"Páginas importadas com sucesso! Total: {self.total_pages} página(s).")
            return True
        except Exception as e:
            QMessageBox.critical(self, "Erro ao Importar PDF", f"Falha ao importar páginas do PDF:\n{e}")
            return False

    def insert_image_pages(self, image_paths, insert_at_idx, fit_to_a4=True):
        """Importa uma ou mais imagens como novas páginas no documento"""
        if not image_paths:
            return False
        if not self.doc:
            self.doc = pymupdf.open()
            self.total_pages = 0

        insert_pos = max(0, min(insert_at_idx, self.total_pages))
        cur_pos = insert_pos
        inserted_count = 0

        try:
            with self._undoable("inserir imagens", insert_pos):
                for img_path in image_paths:
                    if not os.path.exists(img_path):
                        continue
                    pix = pymupdf.Pixmap(img_path)
                    img_w, img_h = pix.width, pix.height
                    pix = None

                    if fit_to_a4:
                        if img_w > img_h:
                            page_w, page_h = 841.89, 595.28
                        else:
                            page_w, page_h = 595.28, 841.89

                        margin = 20.0
                        avail_w = page_w - (2 * margin)
                        avail_h = page_h - (2 * margin)
                        scale = min(avail_w / img_w, avail_h / img_h)
                        dest_w = img_w * scale
                        dest_h = img_h * scale
                        dest_x = margin + (avail_w - dest_w) / 2
                        dest_y = margin + (avail_h - dest_h) / 2
                        rect = pymupdf.Rect(dest_x, dest_y, dest_x + dest_w, dest_y + dest_h)
                    else:
                        page_w, page_h = float(img_w), float(img_h)
                        rect = pymupdf.Rect(0, 0, page_w, page_h)

                    page = self.doc.new_page(pno=cur_pos, width=page_w, height=page_h)
                    page.insert_image(rect, filename=img_path)
                    cur_pos += 1
                    inserted_count += 1

            self.total_pages = len(self.doc)
            self.current_page_idx = insert_pos
            self.documentModified.emit()
            self.render_current_page()
            self.statusMessage.emit(f"{inserted_count} página(s) de imagem inserida(s). Total: {self.total_pages} página(s).")
            return True
        except Exception as e:
            QMessageBox.critical(self, "Erro ao Inserir Imagem como Página", f"Falha ao inserir imagens:\n{e}")
            return False

    def insert_text_page(self, text, title="", insert_at_idx=None, orientation="portrait", font_size=12, text_color=(0, 0, 0), bg_color=None, align_code=pymupdf.TEXT_ALIGN_LEFT):
        """Insere uma ou mais páginas formatadas com texto no documento"""
        if not self.doc:
            self.doc = pymupdf.open()
            self.total_pages = 0

        insert_pos = self.total_pages if insert_at_idx is None else max(0, min(insert_at_idx, self.total_pages))
        
        try:
            from dialogs import add_text_pages_to_doc
            with self._undoable("inserir página de texto", insert_pos):
                pages_added = add_text_pages_to_doc(
                    self.doc, text, title=title, orientation=orientation,
                    font_size=font_size, text_color=text_color, bg_color=bg_color,
                    align_code=align_code, insert_pos=insert_pos
                )

            self.total_pages = len(self.doc)
            self.current_page_idx = insert_pos
            self.documentModified.emit()
            self.render_current_page()
            self.statusMessage.emit(f"{pages_added} página(s) de texto inserida(s). Total: {self.total_pages} página(s).")
            return True
        except Exception as e:
            QMessageBox.critical(self, "Erro ao Inserir Página de Texto", f"Falha ao inserir página de texto:\n{e}")
            return False

    # --- Navegação e Zoom ---

    def go_to_page(self, page_idx):
        if not self.doc or page_idx < 0 or page_idx >= self.total_pages:
            return
        if self.current_page_idx != page_idx or not self.current_page:
            self.current_page_idx = page_idx
            self.render_current_page()

    def next_page(self):
        if self.current_page_idx + 1 < self.total_pages:
            self.go_to_page(self.current_page_idx + 1)

    def prev_page(self):
        if self.current_page_idx > 0:
            self.go_to_page(self.current_page_idx - 1)

    def first_page(self):
        self.go_to_page(0)

    def last_page(self):
        if self.total_pages > 0:
            self.go_to_page(self.total_pages - 1)

    def set_zoom(self, zoom_value, fit_mode=None):
        zoom_value = max(0.2, min(zoom_value, 5.0))
        self.zoom = zoom_value
        self.fit_mode = fit_mode
        self.zoomChanged.emit(self.zoom)
        self.render_current_page()

    def zoom_in(self):
        self.set_zoom(self.zoom * 1.2, fit_mode=None)

    def zoom_out(self):
        self.set_zoom(self.zoom / 1.2, fit_mode=None)

    def fit_width(self):
        if not self.doc or not self.current_page:
            return
        self.fit_mode = 'width'
        viewport_width = self.viewport().width() - 60
        if viewport_width > 100:
            target_zoom = viewport_width / self.pdf_page_rect.width
            self.set_zoom(target_zoom, fit_mode='width')

    def fit_page(self):
        if not self.doc or not self.current_page:
            return
        self.fit_mode = 'page'
        viewport_width = self.viewport().width() - 60
        viewport_height = self.viewport().height() - 60
        if viewport_width > 100 and viewport_height > 100:
            zoom_x = viewport_width / self.pdf_page_rect.width
            zoom_y = viewport_height / self.pdf_page_rect.height
            target_zoom = min(zoom_x, zoom_y)
            self.set_zoom(target_zoom, fit_mode='page')

    def rotate_clockwise(self):
        self.rotation = (self.rotation + 90) % 360
        self.render_current_page()

    def rotate_counter_clockwise(self):
        self.rotation = (self.rotation - 90) % 360
        self.render_current_page()

    def set_ui_theme(self, is_dark):
        self.is_dark_theme = is_dark
        if is_dark:
            self.setStyleSheet("border: none; background-color: #0f141f;")
        elif self.page_filter == "sepia":
            self.setStyleSheet("border: none; background-color: #e5dcc8;")
        else:
            self.setStyleSheet("border: none; background-color: #e3e7f0;")
        self.canvas.update()

    def set_page_filter(self, filter_mode):
        """'normal', 'sepia', 'invert'"""
        self.page_filter = filter_mode
        if not self.is_dark_theme:
            bg = "#e5dcc8" if filter_mode == "sepia" else "#e3e7f0"
            self.setStyleSheet(f"border: none; background-color: {bg};")
        self.render_current_page()

    def set_render_mode(self, mode):
        # Compatibilidade retroativa
        if mode in ("normal", "sepia", "invert"):
            self.set_page_filter(mode)
        elif mode == "dark":
            self.set_ui_theme(True)
            self.set_page_filter("normal")

    def set_search_matches(self, matches, current_match_idx=-1):
        self.search_matches = matches
        self.current_page_match_idx = current_match_idx
        self.canvas.update()

    def render_current_page(self):
        if not self.doc or self.total_pages == 0:
            return

        self.canvas.finish_inline_edit()
        self._lines_cache = None
        self._images_cache = None
        self.current_page = self.doc.load_page(self.current_page_idx)
        self.pdf_page_rect = self.current_page.rect

        if self.fit_mode == 'width':
            vw = self.viewport().width() - 60
            if vw > 100:
                self.zoom = vw / self.pdf_page_rect.width
        elif self.fit_mode == 'page':
            vw = self.viewport().width() - 60
            vh = self.viewport().height() - 60
            if vw > 100 and vh > 100:
                self.zoom = min(vw / self.pdf_page_rect.width, vh / self.pdf_page_rect.height)

        dpr = self.devicePixelRatioF() if hasattr(self, 'devicePixelRatioF') else 1.0
        cache_key = (
            self.current_page_idx,
            round(self.zoom, 4),
            self.rotation,
            self.page_filter,
            round(dpr, 2),
        )

        cached = self._render_cache.get(cache_key)
        if cached is not None:
            self._render_cache.move_to_end(cache_key)
            pixmap, display_size = cached
        else:
            render_scale = self.zoom * dpr
            matrix = pymupdf.Matrix(render_scale, render_scale).prerotate(self.rotation)
            pix = self.current_page.get_pixmap(matrix=matrix, alpha=False)

            if self.page_filter == "invert":
                pix.invert_irect()

            qimg = QImage(
                pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888
            ).copy()
            qimg.setDevicePixelRatio(dpr)
            pixmap = QPixmap.fromImage(qimg)
            display_size = QSize(
                int(self.pdf_page_rect.width * self.zoom),
                int(self.pdf_page_rect.height * self.zoom),
            )
            self._render_cache[cache_key] = (pixmap, display_size)
            while len(self._render_cache) > self.MAX_CACHE_PAGES:
                self._render_cache.popitem(last=False)

        self.canvas.update_pixmap(pixmap, display_size)
        self.pageChanged.emit(self.current_page_idx + 1, self.total_pages)

    def wheelEvent(self, event):
        if event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            delta = event.angleDelta().y()
            if delta > 0:
                self.zoom_in()
            else:
                self.zoom_out()
            event.accept()
        else:
            vbar = self.verticalScrollBar()
            delta = event.angleDelta().y()
            if delta < 0 and vbar.value() == vbar.maximum():
                if self.current_page_idx + 1 < self.total_pages:
                    self.next_page()
                    vbar.setValue(vbar.minimum())
                    event.accept()
                    return
            elif delta > 0 and vbar.value() == vbar.minimum():
                if self.current_page_idx > 0:
                    self.prev_page()
                    vbar.setValue(vbar.maximum())
                    event.accept()
                    return
            super().wheelEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.fit_mode in ('width', 'page'):
            self.render_current_page()
