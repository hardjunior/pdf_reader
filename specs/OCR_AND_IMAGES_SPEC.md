# Especificação de OCR e Gestão de Imagens (`OCR_AND_IMAGES_SPEC`)

## Objetivo
Permitir converter páginas digitalizadas e imagens embutidas em texto local (sem enviar dados para a nuvem) e oferecer operações diretas sobre imagens dentro de ficheiros PDF.

## Backends de OCR (`ocr_engine.py`)

| Prioridade | Backend | Requisitos | Saída |
| --- | --- | --- | --- |
| 1 | `windows` (`Windows.Media.Ocr`) | Windows 10/11 com pacote de idioma instalado | JSON UTF-8 com texto, idioma, dimensões, linhas e palavras com `BoundingRect`. |
| 2 | `tesseract` (fallback) | Executável `tesseract` disponível no `PATH` | Saída `tsv` nível 5 convertida em `OcrLine` / `OcrWord`. |

### Contrato de Dados
```python
OcrWord(text: str, x: float, y: float, width: float, height: float)
OcrLine(text: str, words: list[OcrWord])  # .bbox -> (x0, y0, x1, y1)
OcrResult(text, lines, engine, language, image_width, image_height)
```

### Mapeamento Geométrico
Para converter uma caixa `(px0, py0, px1, py1)` em pixels da imagem para o retângulo alvo `(tx0, ty0, tx1, ty1)` no PDF:

```text
rx0 = tx0 + (px0 / img_w) * (tx1 - tx0)
ry0 = ty0 + (py0 / img_h) * (ty1 - ty0)
rx1 = tx0 + (px1 / img_w) * (tx1 - tx0)
ry1 = ty0 + (py1 / img_h) * (ty1 - ty0)
```

O tamanho de fonte estimado para a camada invisível usa `clamp(round(altura_pt * 0.85, 1), 6.0, 72.0)`.

## Modos de Aplicação do OCR

1. **Copiar Texto:** coloca o texto revisado na área de transferência sem alterar o PDF.
2. **Tornar Pesquisável (OCR):** insere cada linha via `page.insert_text(..., render_mode=3)` dentro do retângulo da imagem/página. O aspeto visual original permanece intacto; `Ctrl+F` e seleção passam a funcionar.
3. **Substituir por Texto Editável:** aplica redação (`add_redact_annot` + `apply_redactions`) na área alvo e insere anotação `FreeText` editável com fonte, cor e preenchimento selecionados pelo utilizador.
4. **Nova Página de Texto:** cria uma página formatada a seguir à página atual usando o texto reconhecido.

## Gestão de Imagens Embutidas
- **Deteção:** `page.get_image_info(xrefs=True)` com cache por página (`PDFViewer._images_cache`). Em caso de sobreposição no clique direito, seleciona-se a imagem de menor área.
- **Extração:** `doc.extract_image(xref)`; se não houver `xref`, renderiza a região `rect` a 220 DPI em PNG.
- **Substituição:** operação `_undoable` que redige a região antiga e insere a nova imagem com `keep_proportion=True`.
- **Remoção:** operação `_undoable` que aplica redação branca na região da imagem.

## Casos de Borda
- Imagem sem texto legível: exibe aviso informativo sem alterar o documento.
- Timeout ou erro do subprocesso PowerShell/Tesseract: capturado pelo `OcrWorker` e reportado via sinal `failed_ocr`, mantendo a UI responsiva.
- Fechar diálogo com OCR em curso: `closeEvent` aguarda término curto da thread com `wait(2000)`.
