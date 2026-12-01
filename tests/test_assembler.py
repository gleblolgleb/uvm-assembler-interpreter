"""Проверки разбора YAML и CLI второго этапа ассемблера УВМ варианта 27."""

import copy
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from assembler import AssemblyError, assemble_file, assemble_text

EXPECTED = [
    {"A": 48, "B": 73, "C": 791},
    {"A": 57, "B": 27, "C": 77, "D": 46},
    {"A": 61, "B": 318, "C": 42},
    {"A": 55, "B": 2, "C": 9},
]



class AssemblerTests(unittest.TestCase):
    """Сверить все команды со спецификацией и проверить ошибки ввода."""

    def setUp(self):
        """Загрузить исходную тестовую программу."""
        self.path = ROOT / "examples/specification.yaml"
        self.commands = yaml.safe_load(self.path.read_text("utf-8"))

    def test_specification(self):
        """Поля всех четырех команд точно совпадают с методичкой."""
        self.assertEqual(assemble_file(self.path), EXPECTED)

    def test_each_instruction_separately(self):
        """Каждая команда поддерживается самостоятельно."""
        for command, expected in zip(self.commands, EXPECTED):
            with self.subTest(operation=command["op"]):
                self.assertEqual(assemble_text(yaml.safe_dump([command])),
                                 [expected])

    def test_field_bounds(self):
        """Проверить ноль, максимум и выход за ширину каждого поля."""
        limits = [
            {"register": 127, "value": 1023},
            {"base_register": 127, "target_register": 127, "offset": 63},
            {"address": 16777215, "source_register": 127},
            {"target_register": 127, "source_register": 127},
        ]
        for original, fields in zip(self.commands, limits):
            for field, maximum in fields.items():
                for value in (0, maximum):
                    with self.subTest(field=field, value=value):
                        command = dict(original, **{field: value})
                        assemble_text(yaml.safe_dump([command]))
                for value in (-1, maximum + 1, True, 1.5, "1", None):
                    with self.subTest(field=field, invalid=value):
                        command = dict(original, **{field: value})
                        with self.assertRaises(AssemblyError):
                            assemble_text(yaml.safe_dump([command]))

    def test_missing_and_extra_fields(self):
        """Отклонить пропуски и опечатки во всех командах."""
        for original in self.commands:
            for field in original:
                command = copy.copy(original)
                del command[field]
                with self.subTest(field=field, operation=original["op"]):
                    with self.assertRaises(AssemblyError):
                        assemble_text(yaml.safe_dump([command]))
            command = dict(original, typo=0)
            with self.assertRaises(AssemblyError):
                assemble_text(yaml.safe_dump([command]))

    def test_bad_programs(self):
        """Отклонить неверный YAML, типы, операции, ключи и опасные теги."""
        cases = ("", "{}", "null", "[1]", "- op: unknown", "[",
                 "- {op: load_const, register: 1, value: 1, value: 2}",
                 "- {op: load_const, 1: 2}",
                 "!!python/object/apply:os.system ['echo unexpected']")
        for text in cases:
            with self.subTest(text=text):
                with self.assertRaises(AssemblyError):
                    assemble_text(text)

    def test_comments_empty_and_flow_yaml(self):
        """Поддержать обычные формы записи YAML и пустую программу."""
        self.assertEqual(assemble_text("[] # нет команд"), [])
        text = ("# команда\n- {op: popcnt, target_register: 2, "
                "source_register: 9}")
        self.assertEqual(assemble_text(text), [EXPECTED[-1]])


class CliTests(unittest.TestCase):
    """Проверить обязательные аргументы, тестовый режим и ошибки файла."""

    def invoke(self, arguments):
        """Запустить настоящий CLI-процесс с UTF-8 в потоках вывода."""
        return subprocess.run(
            [sys.executable, str(ROOT / "src/main.py"), *arguments],
            capture_output=True, text=True, encoding="utf-8",
            env=dict(os.environ, PYTHONIOENCODING="utf-8"),
        )

    def test_test_mode(self):
        """Создать двоичный файл и вывести байты всех тестов УВМ."""
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "program.bin"
            result = self.invoke([
                "-i", str(ROOT / "examples/specification.yaml"),
                "-o", str(output), "--test",
            ])
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.splitlines(), [
                "Размер двоичного файла: 15 байт",
                "0x70, 0xF2, 0x62", "0xF9, 0xA6, 0xE9, 0x02",
                "0xBD, 0x4F, 0x00, 0x80, 0x0A", "0xB7, 0x20, 0x01",
            ])
            self.assertEqual(result.stderr, "")
            self.assertEqual(output.read_bytes(), bytes.fromhex(
                "70 F2 62 F9 A6 E9 02 BD 4F 00 80 0A B7 20 01"))

    def test_regular_mode(self):
        """Без --test записать файл и вывести только его размер."""
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "program.bin"
            output.write_bytes(b"unchanged")
            result = self.invoke([
                "--input", str(ROOT / "examples/specification.yaml"),
                "--output", str(output),
            ])
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(),
                             "Размер двоичного файла: 15 байт")
            self.assertEqual(output.stat().st_size, 15)

    def test_required_arguments(self):
        """Отсутствие каждого обязательного пути дает ошибку CLI."""
        for args in ([], ["--input", "input.yaml"], ["--output", "out.bin"]):
            with self.subTest(arguments=args):
                result = self.invoke(args)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")

    def test_file_errors(self):
        """Ошибки файла не дают частичного вывода или traceback."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad program.yaml"
            args = ["-i", str(path), "-o", "out.bin", "--test"]
            result = self.invoke(args)
            self.assertEqual(result.returncode, 2)
            for content in (b"\xff", b"- op: unknown", b"["):
                with self.subTest(content=content):
                    path.write_bytes(content)
                    result = self.invoke(args)
                    self.assertEqual(result.returncode, 2)
                    self.assertEqual(result.stdout, "")
                    self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
