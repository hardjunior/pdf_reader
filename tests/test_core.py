"""Testes unitários para módulos de lógica pura (sem exigir GUI)."""

import json
import os
import tempfile
import unittest

import ocr_engine
import single_instance
import styles


class TestSingleInstanceProtocol(unittest.TestCase):
    def test_encode_decode_open(self):
        with tempfile.TemporaryDirectory() as tmp:
            p1 = os.path.join(tmp, "doc1.pdf")
            p2 = os.path.join(tmp, "doc2.pdf")
            raw = single_instance.encode_ipc_message([f'"{p1}"', p2, p1])
            self.assertTrue(raw.endswith(b"\n"))
            action, files = single_instance.decode_ipc_message(raw)
            self.assertEqual(action, single_instance.ACTION_OPEN)
            self.assertEqual(len(files), 2)
            self.assertEqual(files[0], os.path.abspath(p1))
            self.assertEqual(files[1], os.path.abspath(p2))

    def test_encode_decode_activate(self):
        raw = single_instance.encode_ipc_message([])
        action, files = single_instance.decode_ipc_message(raw)
        self.assertEqual(action, single_instance.ACTION_ACTIVATE)
        self.assertEqual(files, [])

    def test_decode_invalid_inputs(self):
        self.assertEqual(single_instance.decode_ipc_message(b""), ("", []))
        self.assertEqual(single_instance.decode_ipc_message(b"not-json\n"), ("", []))
        bad_ver = json.dumps({"v": 99, "action": "open", "files": []}).encode("utf-8")
        self.assertEqual(single_instance.decode_ipc_message(bad_ver), ("", []))
        bad_files = json.dumps({"v": 1, "action": "open", "files": [123]}).encode("utf-8")
        self.assertEqual(single_instance.decode_ipc_message(bad_files), ("", []))


class TestOcrEngine(unittest.TestCase):
    def test_map_pixel_box_to_pdf_rect(self):
        rect = ocr_engine.map_pixel_box_to_pdf_rect(
            (100, 200, 500, 250),
            (1000, 1000),
            (50, 100, 550, 600),
        )
        self.assertAlmostEqual(rect[0], 100.0)
        self.assertAlmostEqual(rect[1], 200.0)
        self.assertAlmostEqual(rect[2], 300.0)
        self.assertAlmostEqual(rect[3], 225.0)

    def test_estimate_font_size(self):
        self.assertEqual(ocr_engine.estimate_font_size(0), 12.0)
        self.assertEqual(ocr_engine.estimate_font_size(2.0), 6.0)
        self.assertEqual(ocr_engine.estimate_font_size(200.0), 72.0)
        self.assertEqual(ocr_engine.estimate_font_size(20.0), 17.0)

    def test_parse_ocr_json_payload(self):
        payload = json.dumps({
            "text": "Ola Mundo",
            "language": "pt-PT",
            "image_width": 800,
            "image_height": 600,
            "lines": [
                {
                    "text": "Ola Mundo",
                    "words": [
                        {"text": "Ola", "x": 10, "y": 20, "width": 40, "height": 16},
                        {"text": "Mundo", "x": 58, "y": 20, "width": 60, "height": 16},
                    ],
                }
            ],
        })
        result = ocr_engine.parse_ocr_json_payload(payload, engine="windows-ocr")
        self.assertEqual(result.text, "Ola Mundo")
        self.assertEqual(result.language, "pt-PT")
        self.assertEqual(len(result.lines), 1)
        self.assertEqual(result.lines[0].bbox, (10.0, 20.0, 118.0, 36.0))

    def test_parse_tesseract_tsv(self):
        tsv = "\n".join([
            "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext",
            "5\t1\t1\t1\t1\t1\t10\t20\t30\t12\t95\tTeste",
            "5\t1\t1\t1\t1\t2\t46\t20\t28\t12\t92\tPDF",
            "5\t1\t1\t1\t2\t1\t10\t40\t40\t12\t88\tLinha2",
        ])
        result = ocr_engine.parse_tesseract_tsv(tsv, image_size=(200, 100), language="por")
        self.assertEqual(result.text, "Teste PDF\nLinha2")
        self.assertEqual(len(result.lines), 2)
        self.assertEqual(result.lines[0].words[1].text, "PDF")

    def test_normalize_tesseract_lang(self):
        self.assertEqual(ocr_engine._normalize_tesseract_lang("pt-PT"), "por")
        self.assertEqual(ocr_engine._normalize_tesseract_lang("en-US"), "eng")
        self.assertEqual(ocr_engine._normalize_tesseract_lang("es-ES"), "spa")
        self.assertEqual(ocr_engine._normalize_tesseract_lang(""), "")


class TestStylesDesignTokens(unittest.TestCase):
    def test_no_pure_black_or_white_in_palettes(self):
        forbidden = {"#000", "#000000", "#fff", "#ffffff"}
        for name, palette in styles.PALETTES.items():
            for token, value in palette.items():
                if isinstance(value, str) and value.startswith("#"):
                    self.assertNotIn(
                        value.lower(),
                        forbidden,
                        f"Tema '{name}' usa cor pura proibida no token '{token}': {value}",
                    )

    def test_all_themes_generate_valid_qss(self):
        for name in ("light", "dark", "sepia"):
            qss = styles.get_theme_stylesheet(name)
            search_qss = styles.get_search_bar_style(name)
            self.assertIn("QMainWindow", qss)
            self.assertNotIn("{{", qss)
            self.assertNotIn("}}", qss)
            self.assertIn("search_bar_frame", search_qss)


if __name__ == "__main__":
    unittest.main()
