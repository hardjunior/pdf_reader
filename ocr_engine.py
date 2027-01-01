"""
Motor de OCR (Imagem → Texto) sem dependências externas obrigatórias.

Ordem de prioridade automática:
1. Windows OCR nativo (`Windows.Media.Ocr`) via PowerShell (Windows 10/11).
   Não exige instalar Tesseract e aproveita os idiomas já presentes no sistema.
2. Tesseract OCR (`tesseract` no PATH), caso esteja instalado e seja escolhido.

Devolve texto completo, linhas e palavras com caixas delimitadoras (bounding
boxes) em pixels da imagem, permitindo:
- copiar/editar o texto extraído;
- aplicar camada de texto invisível pesquisável no PDF (`render_mode=3`);
- substituir uma imagem digitalizada por texto editável preservando posições.

Consulte `specs/OCR_AND_IMAGES_SPEC.md` para detalhes de mapeamento geométrico.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class OcrWord:
    """Uma palavra reconhecida pelo motor OCR em coordenadas da imagem (pixels)."""

    text: str
    x: float
    y: float
    width: float
    height: float


@dataclass
class OcrLine:
    """Uma linha de texto reconhecida, agregando as respetivas palavras."""

    text: str
    words: List[OcrWord] = field(default_factory=list)

    @property
    def bbox(self) -> Tuple[float, float, float, float]:
        if not self.words:
            return (0.0, 0.0, 0.0, 0.0)
        x0 = min(w.x for w in self.words)
        y0 = min(w.y for w in self.words)
        x1 = max(w.x + w.width for w in self.words)
        y1 = max(w.y + w.height for w in self.words)
        return (x0, y0, x1, y1)


@dataclass
class OcrResult:
    """Resultado estruturado de uma operação de OCR."""

    text: str
    lines: List[OcrLine] = field(default_factory=list)
    engine: str = ""
    language: str = ""
    image_width: int = 0
    image_height: int = 0


def map_pixel_box_to_pdf_rect(
    pixel_box: Tuple[float, float, float, float],
    image_size: Tuple[int, int],
    target_pdf_rect: Tuple[float, float, float, float],
) -> Tuple[float, float, float, float]:
    """
    Mapeia uma caixa `(x0, y0, x1, y1)` em pixels da imagem para coordenadas
    PDF `(rx0, ry0, rx1, ry1)` dentro de `target_pdf_rect`.
    """
    img_w = max(1, int(image_size[0]))
    img_h = max(1, int(image_size[1]))
    tx0, ty0, tx1, ty1 = target_pdf_rect
    tw = tx1 - tx0
    th = ty1 - ty0
    px0, py0, px1, py1 = pixel_box
    return (
        tx0 + (px0 / img_w) * tw,
        ty0 + (py0 / img_h) * th,
        tx0 + (px1 / img_w) * tw,
        ty0 + (py1 / img_h) * th,
    )


def estimate_font_size(pdf_box_height: float, minimum: float = 6.0, maximum: float = 72.0) -> float:
    """Estima o tamanho de fonte em pontos a partir da altura de uma linha em PDF."""
    if pdf_box_height <= 0:
        return 12.0
    size = pdf_box_height * 0.85
    return max(minimum, min(maximum, round(size, 1)))


def parse_ocr_json_payload(raw_json: str, engine: str = "windows-ocr") -> OcrResult:
    """Converte o JSON emitido pelo backend de OCR num `OcrResult` tipado."""
    data = json.loads(raw_json)
    lines: List[OcrLine] = []
    for raw_line in data.get("lines", []) or []:
        words: List[OcrWord] = []
        for raw_word in raw_line.get("words", []) or []:
            text = str(raw_word.get("text", "")).strip()
            if not text:
                continue
            words.append(
                OcrWord(
                    text=text,
                    x=float(raw_word.get("x", 0.0)),
                    y=float(raw_word.get("y", 0.0)),
                    width=float(raw_word.get("width", 0.0)),
                    height=float(raw_word.get("height", 0.0)),
                )
            )
        line_text = str(raw_line.get("text", "")).strip()
        if not line_text and words:
            line_text = " ".join(w.text for w in words)
        if line_text:
            lines.append(OcrLine(text=line_text, words=words))

    full_text = str(data.get("text", "")).strip()
    if not full_text and lines:
        full_text = "\n".join(line.text for line in lines)

    return OcrResult(
        text=full_text,
        lines=lines,
        engine=engine,
        language=str(data.get("language", "")),
        image_width=int(data.get("image_width", 0) or 0),
        image_height=int(data.get("image_height", 0) or 0),
    )


def parse_tesseract_tsv(tsv_text: str, image_size: Tuple[int, int] = (0, 0), language: str = "") -> OcrResult:
    """Converte a saída TSV do Tesseract num `OcrResult` com palavras e linhas."""
    lines_map: Dict[Tuple[int, int, int], List[OcrWord]] = {}
    rows = tsv_text.splitlines()
    if not rows:
        return OcrResult(text="", engine="tesseract", language=language)

    for row in rows[1:]:
        cols = row.split("\t")
        if len(cols) < 12:
            continue
        try:
            level = int(cols[0])
            block_num = int(cols[2])
            par_num = int(cols[3])
            line_num = int(cols[4])
            left = float(cols[6])
            top = float(cols[7])
            width = float(cols[8])
            height = float(cols[9])
            conf = float(cols[10])
        except ValueError:
            continue
        text = cols[11].strip()
        if level != 5 or not text or conf < 0:
            continue
        key = (block_num, par_num, line_num)
        lines_map.setdefault(key, []).append(
            OcrWord(text=text, x=left, y=top, width=width, height=height)
        )

    lines: List[OcrLine] = []
    for key in sorted(lines_map.keys()):
        words = lines_map[key]
        lines.append(OcrLine(text=" ".join(w.text for w in words), words=words))

    return OcrResult(
        text="\n".join(line.text for line in lines),
        lines=lines,
        engine="tesseract",
        language=language,
        image_width=image_size[0],
        image_height=image_size[1],
    )


# Script PowerShell para invocar `Windows.Media.Ocr` sem dependências externas.
_WINRT_OCR_LIST_LANGS_PS = r"""
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime] | Out-Null
$langs = [Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages | ForEach-Object {
    @{ tag = $_.LanguageTag; name = $_.DisplayName }
}
ConvertTo-Json -InputObject @($langs) -Compress
"""

_WINRT_OCR_RUN_PS = r"""
param(
    [Parameter(Mandatory=$true)][string]$ImagePath,
    [string]$LangTag = ""
)
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime

$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]

function Await($WinRtTask, $ResultType) {
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    return $netTask.Result
}

[Windows.Storage.StorageFile, Windows.Storage, ContentType=WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType=WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics.Imaging, ContentType=WindowsRuntime] | Out-Null
[Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime] | Out-Null
[Windows.Globalization.Language, Windows.Globalization, ContentType=WindowsRuntime] | Out-Null

$file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($ImagePath)) ([Windows.Storage.StorageFile])
$stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
try {
    $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
} finally {
    $stream.Dispose()
}

if ($LangTag) {
    $lang = New-Object Windows.Globalization.Language($LangTag)
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($lang)
} else {
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
}
if (-not $engine) {
    throw "Nenhum idioma de OCR disponivel no Windows."
}

$ocrResult = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])

$lines = @()
foreach ($line in $ocrResult.Lines) {
    $words = @()
    foreach ($word in $line.Words) {
        $rect = $word.BoundingRect
        $words += @{
            text = $word.Text
            x = [double]$rect.X
            y = [double]$rect.Y
            width = [double]$rect.Width
            height = [double]$rect.Height
        }
    }
    $lines += @{
        text = $line.Text
        words = @($words)
    }
}

$payload = @{
    text = $ocrResult.Text
    language = $engine.RecognizerLanguage.LanguageTag
    image_width = [int]$bitmap.PixelWidth
    image_height = [int]$bitmap.PixelHeight
    lines = @($lines)
}
ConvertTo-Json -InputObject $payload -Depth 6 -Compress
"""


def _creation_flags() -> int:
    return subprocess.CREATE_NO_WINDOW if os.name == "nt" and hasattr(subprocess, "CREATE_NO_WINDOW") else 0


def list_windows_ocr_languages() -> List[Dict[str, str]]:
    """Lista os idiomas de OCR disponíveis no Windows 10/11 (vazio se indisponível)."""
    if os.name != "nt":
        return []
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", _WINRT_OCR_LIST_LANGS_PS],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
            creationflags=_creation_flags(),
        )
        if proc.returncode != 0 or not proc.stdout.strip():
            return []
        raw = json.loads(proc.stdout.strip())
        if isinstance(raw, dict):
            return [raw]
        return [item for item in raw if isinstance(item, dict) and item.get("tag")]
    except Exception:
        return []


def has_tesseract() -> bool:
    """Indica se o executável `tesseract` está disponível no PATH."""
    return shutil.which("tesseract") is not None


def get_available_engines() -> List[Dict[str, str]]:
    """Lista os motores OCR disponíveis neste sistema."""
    engines: List[Dict[str, str]] = []
    langs = list_windows_ocr_languages()
    if langs:
        tags = ", ".join(item["tag"] for item in langs)
        engines.append({"id": "windows", "label": f"Windows OCR nativo ({tags})"})
    if has_tesseract():
        engines.append({"id": "tesseract", "label": "Tesseract OCR (local)"})
    return engines


def run_ocr_on_image_file(
    image_path: str,
    engine: str = "auto",
    language: str = "",
) -> OcrResult:
    """
    Executa OCR sobre um ficheiro de imagem (PNG/JPG/BMP/TIFF).

    Args:
        image_path: Caminho do ficheiro de imagem.
        engine: `"auto"`, `"windows"` ou `"tesseract"`.
        language: Tag de idioma (ex.: `"pt-PT"`, `"pt-BR"`, `"en-US"`, ou `"por"` no Tesseract).
    """
    if not image_path or not os.path.exists(image_path):
        raise FileNotFoundError(f"Imagem não encontrada: {image_path}")

    chosen = engine
    if chosen == "auto":
        chosen = "windows" if os.name == "nt" else ("tesseract" if has_tesseract() else "windows")

    if chosen == "windows":
        try:
            return _run_windows_ocr(image_path, language=language)
        except Exception as win_err:
            if engine == "auto" and has_tesseract():
                return _run_tesseract_ocr(image_path, language=language)
            raise RuntimeError(f"Falha no Windows OCR: {win_err}") from win_err

    if chosen == "tesseract":
        return _run_tesseract_ocr(image_path, language=language)

    raise ValueError(f"Motor OCR desconhecido: {engine}")


def run_ocr_on_image_bytes(
    image_bytes: bytes,
    ext: str = "png",
    engine: str = "auto",
    language: str = "",
) -> OcrResult:
    """Grava bytes temporariamente e executa OCR sobre a imagem."""
    suffix = ext if ext.startswith(".") else f".{ext}"
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(image_bytes)
            tmp_path = tmp.name
        return run_ocr_on_image_file(tmp_path, engine=engine, language=language)
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


def _run_windows_ocr(image_path: str, language: str = "") -> OcrResult:
    abs_img = os.path.abspath(image_path)
    script_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".ps1", delete=False, encoding="utf-8"
        ) as script_file:
            script_file.write(_WINRT_OCR_RUN_PS)
            script_path = script_file.name

        cmd = [
            "powershell",
            "-NoProfile",
            "-NonInteractive",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            script_path,
            "-ImagePath",
            abs_img,
        ]
        if language:
            cmd.extend(["-LangTag", language])

        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
            creationflags=_creation_flags(),
        )
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout or "erro desconhecido").strip()
            raise RuntimeError(err)

        output = proc.stdout.strip()
        if not output:
            return OcrResult(text="", lines=[], engine="windows-ocr", language=language)
        return parse_ocr_json_payload(output, engine="windows-ocr")
    finally:
        if script_path and os.path.exists(script_path):
            try:
                os.remove(script_path)
            except OSError:
                pass


def _run_tesseract_ocr(image_path: str, language: str = "") -> OcrResult:
    exe = shutil.which("tesseract")
    if not exe:
        raise RuntimeError("Tesseract não está instalado ou não está no PATH.")

    cmd = [exe, os.path.abspath(image_path), "stdout", "tsv"]
    lang_code = _normalize_tesseract_lang(language)
    if lang_code:
        cmd.extend(["-l", lang_code])

    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        creationflags=_creation_flags(),
    )
    if proc.returncode != 0:
        err = (proc.stderr or "erro desconhecido").strip()
        raise RuntimeError(f"Tesseract falhou: {err}")

    img_size = (0, 0)
    try:
        from PIL import Image

        with Image.open(image_path) as im:
            img_size = im.size
    except Exception:
        pass

    return parse_tesseract_tsv(proc.stdout, image_size=img_size, language=lang_code)


def _normalize_tesseract_lang(language: str) -> str:
    if not language:
        return ""
    lower = language.lower()
    if lower.startswith("pt"):
        return "por"
    if lower.startswith("en"):
        return "eng"
    if lower.startswith("es"):
        return "spa"
    return language


def apply_ocr_layer_to_page(page, ocr_result: OcrResult, target_rect, dpi_size: Optional[Tuple[int, int]] = None) -> int:
    """
    Insere uma camada de texto invisível (`render_mode=3`) pesquisável e
    selecionável sobre a página ou região de imagem do PDF.

    Retorna o número de linhas inseridas.
    """
    img_w, img_h = dpi_size or (ocr_result.image_width, ocr_result.image_height)
    if img_w <= 0 or img_h <= 0:
        return 0

    trect = (float(target_rect.x0), float(target_rect.y0), float(target_rect.x1), float(target_rect.y1))
    inserted = 0
    for line in ocr_result.lines:
        if not line.words:
            continue
        pdf_box = map_pixel_box_to_pdf_rect(line.bbox, (img_w, img_h), trect)
        font_size = estimate_font_size(pdf_box[3] - pdf_box[1])
        baseline_y = pdf_box[3] - max(1.0, font_size * 0.15)
        try:
            page.insert_text(
                (pdf_box[0], baseline_y),
                line.text,
                fontsize=font_size,
                fontname="helv",
                render_mode=3,  # invisível, mas selecionável e pesquisável (Ctrl+F)
            )
            inserted += 1
        except Exception:
            continue
    return inserted
