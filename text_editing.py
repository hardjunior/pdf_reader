"""
Edição do texto original do PDF, linha a linha (sem dependência da interface).

Um PDF não guarda parágrafos: guarda letras posicionadas. Ao editar uma linha,
mantém-se intacto tudo o que está antes da alteração, remove-se o resto da linha
e volta-se a escrevê-lo com a mesma fonte, tamanho e cor.
"""

import sys
sys.modules['pymupdf.layout'] = None

import os
from contextlib import contextmanager

import pymupdf

FLAG_ITALIC, FLAG_SERIF, FLAG_MONO, FLAG_BOLD = 2, 4, 8, 16

BUILTIN_FONTS = {
    # família: (normal, negrito, itálico, negrito + itálico)
    "sans": ("helv", "hebo", "heit", "hebi"),
    "serif": ("tiro", "tibo", "tiit", "tibi"),
    "mono": ("cour", "cobo", "coit", "cobi"),
}

SYSTEM_FONTS = {
    "calibri": ("calibri.ttf", "calibrib.ttf", "calibrii.ttf", "calibriz.ttf"),
    "verdana": ("verdana.ttf", "verdanab.ttf", "verdanai.ttf", "verdanaz.ttf"),
    "georgia": ("georgia.ttf", "georgiab.ttf", "georgiai.ttf", "georgiaz.ttf"),
    "tahoma": ("tahoma.ttf", "tahomabd.ttf", "tahoma.ttf", "tahomabd.ttf"),
    "trebuchet": ("trebuc.ttf", "trebucbd.ttf", "trebucit.ttf", "trebucbi.ttf"),
    "segoeui": ("segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf", "segoeuiz.ttf"),
}

LAST_RESORT_FONTS = ("segoeui.ttf", "seguisym.ttf")

_font_cache = {}


class EditableLine:
    """Linha de texto da página. Coordenadas 'raw' ignoram a rotação da página."""

    def __init__(self, chars, direction, rect):
        self.chars = chars          # [{'c', 'origin', 'end', 'font', 'size', 'color', 'flags'}]
        self.direction = direction  # vetor unitário de escrita (raw)
        self.rect = rect            # retângulo nas coordenadas visíveis da página

    @property
    def text(self):
        return "".join(ch["c"] for ch in self.chars)

    @property
    def main_char(self):
        """Letra representativa do estilo da linha"""
        return next((ch for ch in self.chars if not ch["c"].isspace()), self.chars[0])


@contextmanager
def _unrotated(page):
    """Trabalha temporariamente com a página sem rotação, para as coordenadas baterem certo"""
    rotation = page.rotation
    if rotation:
        page.set_rotation(0)
    try:
        yield
    finally:
        if rotation:
            page.set_rotation(rotation)


def get_editable_lines(page):
    """Devolve as linhas de texto editáveis (horizontais ou a 90/180/270 graus)"""
    to_visible = page.rotation_matrix
    with _unrotated(page):
        # Sem anotações: as caixas de texto adicionadas são editadas à parte
        flags = pymupdf.TEXT_PRESERVE_WHITESPACE | pymupdf.TEXT_MEDIABOX_CLIP
        textpage = page.get_displaylist(annots=0).get_textpage(flags)
        if not hasattr(textpage, "extractRAWDICT"):
            textpage = pymupdf.TextPage(textpage)  # versões que devolvem o objeto interno
        data = textpage.extractRAWDICT()

    lines = []
    for block in data["blocks"]:
        for line in block.get("lines", []):
            dx, dy = line["dir"]
            if min(abs(dx), abs(dy)) > 0.01:
                continue  # texto inclinado: não é seguro reescrever
            direction = pymupdf.Point(round(dx), round(dy))
            chars = []
            for span in line["spans"]:
                for ch in span["chars"]:
                    box = pymupdf.Rect(ch["bbox"])
                    origin = pymupdf.Point(ch["origin"])
                    length = box.height if direction.y else box.width
                    chars.append({
                        "c": " " if ch["c"] == "\xa0" else ch["c"],
                        "origin": origin,
                        "end": origin + direction * length,
                        "font": span["font"],
                        "size": span["size"],
                        "color": span["color"],
                        "flags": span["flags"],
                    })
            if not "".join(ch["c"] for ch in chars).strip():
                continue
            rect = pymupdf.Rect(line["bbox"]) * to_visible
            rect.normalize()
            lines.append(EditableLine(chars, direction, rect))
    return _join_fragments(lines)


def _join_fragments(lines):
    """Junta pedaços da mesma linha visual (ex.: linhas já editadas) numa só linha"""
    def along(line, point):
        return point * line.direction

    lines = sorted(lines, key=lambda ln: along(ln, ln.chars[0]["origin"]))
    joined = []
    for line in lines:
        first = line.chars[0]
        for target in joined:
            last = target.chars[-1]
            gap_vector = first["origin"] - last["end"]
            d = target.direction
            gap = gap_vector * d
            drift = abs(gap_vector.x * d.y) + abs(gap_vector.y * d.x)
            size = max(first["size"], last["size"])
            if line.direction != d or drift > 0.5 or not -0.1 * size < gap < 0.4 * size:
                continue
            if gap > 0.15 * size and not last["c"].isspace() and not first["c"].isspace():
                target.chars.append({**last, "c": " ", "origin": last["end"], "end": first["origin"]})
            target.chars.extend(line.chars)
            target.rect |= line.rect
            break
        else:
            joined.append(line)
    return joined


def _load_font(key, **kwargs):
    if key not in _font_cache:
        try:
            _font_cache[key] = pymupdf.Font(**kwargs)
        except Exception:
            _font_cache[key] = None
    return _font_cache[key]


def _system_font(filename):
    path = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", filename)
    if not os.path.exists(path):
        return None
    return _load_font(path, fontfile=path)


def _plain_name(font_name):
    return font_name.split("+")[-1].lower().replace(" ", "").replace("-", "")


def _embedded_font(page, style, page_chars):
    """
    Fonte embutida no próprio PDF, se for fiável para reescrever.
    Devolve (fonte, letras permitidas ou None para todas).
    """
    for xref, ext, _type, basefont, *_ in page.get_fonts(full=True):
        if _plain_name(basefont) != _plain_name(style["font"]) or ext in ("n/a", ""):
            continue
        try:
            font = pymupdf.Font(fontbuffer=page.parent.extract_font(xref)[3])
        except Exception:
            continue

        same_font = [ch for ch in page_chars if ch["font"] == style["font"]]
        # Tabelas internas incompletas devolvem letras trocadas: confirma pelas larguras
        reliable = True
        for ch in same_font[:80]:
            if ch["c"].isspace():
                continue
            code = ord(ch["c"])
            real = abs(ch["end"] - ch["origin"]) / ch["size"]
            if not font.has_glyph(code) or abs(font.glyph_advance(code) - real) > 0.05:
                reliable = False
                break
        if not reliable:
            continue
        # Um subconjunto (ABCDEF+Nome) só contém as letras já usadas no documento
        allowed = {ch["c"] for ch in same_font} if "+" in basefont else None
        return font, allowed
    return None, None


def _substitute_fonts(style):
    """Fontes parecidas com a original, por ordem de preferência"""
    name = _plain_name(style["font"])
    flags = style["flags"]
    bold = bool(flags & FLAG_BOLD) or "bold" in name
    italic = bool(flags & FLAG_ITALIC) or "italic" in name or "oblique" in name
    variant = int(bold) + 2 * int(italic)

    for family, files in SYSTEM_FONTS.items():
        if family in name:
            yield _system_font(files[variant])

    if flags & FLAG_MONO or "courier" in name:
        family = "mono"
    elif any(sans in name for sans in ("arial", "helvetica", "sans")):
        family = "sans"
    elif flags & FLAG_SERIF or "times" in name:
        family = "serif"
    else:
        family = "sans"
    builtin = BUILTIN_FONTS[family][variant]
    yield _load_font(builtin, fontname=builtin)

    for filename in LAST_RESORT_FONTS:
        yield _system_font(filename)


class _FontPicker:
    def __init__(self, page, page_chars):
        self.page = page
        self.page_chars = page_chars
        self._embedded = {}
        self._substitutes = {}

    def _prepare(self, style):
        key = (style["font"], style["flags"])
        if key not in self._embedded:
            self._embedded[key] = _embedded_font(self.page, style, self.page_chars)
            self._substitutes[key] = [f for f in _substitute_fonts(style) if f]
        return key

    def pick(self, style, char, prefer_substitute=False):
        key = self._prepare(style)
        font, allowed = self._embedded[key]
        if font and not prefer_substitute:
            if self.has(font, allowed, char):
                return font
            if char == " ":
                # Subconjunto sem espaço: basta avançar, sem embutir outra fonte
                return None
        for font in self._substitutes[key]:
            if font.has_glyph(ord(char)):
                return font
        raise ValueError(f"Nenhuma fonte disponível contém o caractere '{char}'.")

    def embedded_covers(self, style, chars):
        """Evita misturar duas fontes diferentes na mesma palavra"""
        self._prepare(style)
        font, allowed = self._embedded[(style["font"], style["flags"])]
        return bool(font) and all(c == " " or self.has(font, allowed, c) for c in chars)

    @staticmethod
    def has(font, allowed, char):
        if char == " ":
            return bool(font.has_glyph(32))
        return bool(font.has_glyph(ord(char))) and (allowed is None or char in allowed)


def _common_prefix(a, b):
    n = 0
    while n < min(len(a), len(b)) and a[n] == b[n]:
        n += 1
    return n


def replace_line_text(page, line, new_text):
    """
    Altera o texto de uma linha mantendo o estilo. Texto vazio apaga a linha.
    Devolve True se o novo texto couber na página, False se passar da margem.
    Lança ValueError se algum caractere não puder ser escrito (nada é alterado).
    """
    new_text = " ".join(new_text.splitlines())
    old_text = line.text
    if new_text == old_text:
        return True
    if not new_text.strip():
        new_text = ""

    page_chars = [ch for ln in get_editable_lines(page) for ch in ln.chars]

    prefix = _common_prefix(old_text, new_text)
    suffix = _common_prefix(old_text[prefix:][::-1], new_text[prefix:][::-1])
    inserted = new_text[prefix:len(new_text) - suffix]
    kept_tail = line.chars[len(line.chars) - suffix:] if suffix else []

    # O texto novo herda o estilo da letra que substitui, ou da anterior
    if prefix < len(line.chars) - suffix:
        style = line.chars[prefix]
    else:
        style = line.chars[max(0, prefix - 1)]
    if style["c"].isspace():
        before = [ch for ch in line.chars[:prefix] if not ch["c"].isspace()]
        style = before[-1] if before else line.main_char

    with _unrotated(page):
        picker = _FontPicker(page, page_chars)
        direction = line.direction
        start = line.chars[prefix]["origin"] if prefix < len(line.chars) else line.chars[-1]["end"]

        # Planeia tudo antes de tocar na página: [(posição ao longo da linha, letra, fonte, estilo)]
        plan = []
        cursor = 0.0
        use_substitute = not picker.embedded_covers(style, inserted)
        for char in inserted:
            font = picker.pick(style, char, prefer_substitute=use_substitute)
            plan.append((cursor, char, font, style))
            cursor += (font.glyph_advance(ord(char)) if font else 0.25) * style["size"]

        if kept_tail:
            tail_start = kept_tail[0]["origin"]
            tail_ok = {}
            for ch in kept_tail:
                key = (ch["font"], ch["flags"])
                if key not in tail_ok:
                    letters = [c["c"] for c in kept_tail if (c["font"], c["flags"]) == key]
                    tail_ok[key] = picker.embedded_covers(ch, letters)
                offset = (ch["origin"] - tail_start) * direction
                font = picker.pick(ch, ch["c"], prefer_substitute=not tail_ok[key])
                plan.append((cursor + offset, ch["c"], font, ch))
            cursor += (kept_tail[-1]["end"] - tail_start) * direction

        removed = line.chars[prefix:]
        if removed:
            # Faixa fina a meio das letras: apaga esta linha sem tocar nas vizinhas
            up = pymupdf.Point(direction.y, -direction.x)
            for ch in removed:
                a = ch["origin"] + direction * 0.2 + up * (ch["size"] * 0.12)
                b = ch["end"] - direction * 0.2 + up * (ch["size"] * 0.28)
                band = pymupdf.Rect(min(a.x, b.x), min(a.y, b.y), max(a.x, b.x), max(a.y, b.y))
                if not band.is_empty:
                    page.add_redact_annot(band, fill=False, cross_out=False)
            page.apply_redactions(
                images=pymupdf.PDF_REDACT_IMAGE_NONE,
                graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
            )

        # Agrupa por cor (cada escritor só aceita uma)
        writers = {}
        for position, char, font, st in plan:
            if font is None:
                continue
            writer = writers.setdefault(st["color"], pymupdf.TextWriter(page.rect))
            writer.append(
                pymupdf.Point(start.x + position, start.y), char, font=font, fontsize=st["size"]
            )
        # O texto é composto na horizontal e depois rodado para a direção da linha
        turn = pymupdf.Matrix(direction.x, -direction.y, direction.y, direction.x, 0, 0)
        for color, writer in writers.items():
            rgb = tuple(c / 255 for c in pymupdf.sRGB_to_rgb(color))
            morph = None if direction == pymupdf.Point(1, 0) else (start, turn)
            writer.write_text(page, color=rgb, morph=morph)

        end = start + direction * cursor
        return bool(page.rect.contains(end))
