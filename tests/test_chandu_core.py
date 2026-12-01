"""Automated unit tests for Chandu AI Lab core modules."""

import io
import os
import py_compile
import tempfile
import unittest
import wave

import numpy as np

from core.olap_warehouse import OLAPCube, log_feature_access, run_etl
from core.pdf_report import build_experiments_pdf
from core.voice_engine import _decode_wav_bytes, _resample_linear


class TestChanduCore(unittest.TestCase):
    def test_syntax_all_updated_modules(self):
        files = [
            "lab_app.py",
            "style.py",
            "neocortex_page.py",
            "core/olap_warehouse.py",
            "core/pdf_report.py",
            "core/voice_engine.py",
            "pages/brain.py",
            "pages/builder.py",
            "pages/experiments.py",
            "pages/olap_warehouse.py",
        ]
        for path in files:
            py_compile.compile(path, doraise=True)

    def test_pdf_report_generation(self):
        exps = [
            {"name": "OLAP-Test", "model": "mistral", "dataset": "logs", "accuracy": 0.945, "loss": 0.12, "notes": "Fast run"},
            {"name": "DQN-Snake", "model": "dqn", "dataset": "snake", "accuracy": 0.88, "loss": 0.25, "notes": "200 episodes"},
        ]
        pdf_bytes = build_experiments_pdf(exps, analysis_text="Strong convergence observed.")
        self.assertTrue(pdf_bytes.startswith(b"%PDF-1.4"))
        self.assertIn(b"%%EOF", pdf_bytes)
        self.assertGreater(len(pdf_bytes), 400)

    def test_voice_wav_decode_and_resample(self):
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(8000)
            samples = (np.sin(np.linspace(0, 10, 800)) * 16000).astype(np.int16)
            wf.writeframes(samples.tobytes())
        audio, sr = _decode_wav_bytes(buf.getvalue())
        self.assertEqual(sr, 8000)
        self.assertEqual(len(audio), 800)
        resampled = _resample_linear(audio, sr, 16000)
        self.assertEqual(len(resampled), 1600)

    def test_olap_warehouse_and_operations(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test_olap.db")
            res1 = run_etl(db_path=db_path)
            res2 = run_etl(db_path=db_path)
            self.assertEqual(res2["newly_loaded"], 0)
            cube = OLAPCube.from_warehouse(db_path=db_path, auto_etl=False)
            if not cube.is_empty:
                ru = cube.rollup(["feature_category"], "Access Count")
                self.assertFalse(ru.empty)
                pv = cube.pivot("feature_name", "memory_layer", "Access Count")
                self.assertFalse(pv.empty)
                grid = cube.build_3d_cube_grid("feature_name", "memory_layer", "month_label")
                self.assertIn("cells", grid)


if __name__ == "__main__":
    unittest.main()
