"""Проверки процессов, файлов и трёх предметных примеров."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def invoke(*args):
    """Запустить CLI тем же интерпретатором, что и тесты."""
    return subprocess.run(
        [sys.executable, "-m", "config26", *args], capture_output=True,
    )


class CommandTests(unittest.TestCase):
    """Публичный интерфейс и каналы вывода."""

    def check_file(self, name):
        """Получить JSON для предметного примера."""
        result = invoke("--input", EXAMPLES / name)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        return json.loads(result.stdout.decode("utf-8"))

    def test_weather(self):
        self.assertEqual(self.check_file("weather.cfg"), {
            "Station": "Казань", "Frost": {"Threshold": -18.5, "Unit": "°C"},
            "Altitude": 135.0,
        })

    def test_library(self):
        tariff = {"Days": 14.0, "DailyFee": 2.5}
        self.assertEqual(self.check_file("library.cfg"), {
            "Branch": "Центральная библиотека", "AdultRoom": tariff,
            "YouthRoom": tariff,
        })

    def test_studio(self):
        channel = {"Name": "Вокал", "GainDb": -6.0}
        self.assertEqual(self.check_file("studio.cfg"), {
            "Project": "Утренняя запись", "Mixer": {"Channel1": channel},
            "SampleRate": 48000.0,
        })

    def test_path_with_spaces_and_utf8_bom(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "мой пример.cfg"
            path.write_text("q(Ёж)", encoding="utf-8-sig")
            result = invoke("-i", path)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout.decode("utf-8")), "Ёж")

    def test_error_has_filename_and_position(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "ошибка.cfg"
            path.write_text("{\nA = ?}", encoding="utf-8")
            result = invoke("-i", path)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertIn("ошибка.cfg: 2:5:", result.stderr.decode("utf-8"))

    def test_unreadable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.cfg"
            missing = invoke("-i", path)
            path.write_bytes(b"\xff")
            invalid = invoke("-i", path)
        for result in (missing, invalid):
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, b"")
            self.assertIn(b"input.cfg", result.stderr)

    def test_required_input_flag(self):
        result = invoke()
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, b"")
        self.assertIn(b"--input", result.stderr)
