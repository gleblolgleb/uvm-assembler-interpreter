"""Проверки машинного кода по независимым байтам спецификации УВМ."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from assembler import AssemblyError, assemble_file
from machine_code import encode_instruction, encode_program, write_program

SAMPLES = (
    ({"A": 48, "B": 73, "C": 791}, "70 F2 62"),
    ({"A": 57, "B": 27, "C": 77, "D": 46}, "F9 A6 E9 02"),
    ({"A": 61, "B": 318, "C": 42}, "BD 4F 00 80 0A"),
    ({"A": 55, "B": 2, "C": 9}, "B7 20 01"),
)
EXPECTED = bytes.fromhex("70 F2 62 F9 A6 E9 02 BD 4F 00 80 0A B7 20 01")


class MachineCodeTests(unittest.TestCase):
    """Проверить все форматы команд и сохранение бинарного результата."""

    def test_specification_bytes(self):
        """Точно воспроизвести каждый байтовый тест методички."""
        for fields, hexadecimal in SAMPLES:
            with self.subTest(opcode=fields["A"]):
                self.assertEqual(encode_instruction(fields),
                                 bytes.fromhex(hexadecimal))

    def test_complete_yaml_program(self):
        """Сборка файла всех тестов дает ровно 15 ожидаемых байтов."""
        instructions = assemble_file(ROOT / "examples/specification.yaml")
        self.assertEqual(b"".join(encode_program(instructions)), EXPECTED)
        self.assertEqual(len(EXPECTED), 15)

    def test_zero_and_maximum_fields(self):
        """Проверить упаковку всех битов и нули в неиспользуемых битах."""
        cases = (
            ({"A": 48, "B": 0, "C": 0}, "30 00 00"),
            ({"A": 48, "B": 127, "C": 1023}, "F0 FF 7F"),
            ({"A": 57, "B": 0, "C": 0, "D": 0}, "39 00 00 00"),
            ({"A": 57, "B": 127, "C": 127, "D": 63}, "F9 FF FF 03"),
            ({"A": 61, "B": 0, "C": 0}, "3D 00 00 00 00"),
            ({"A": 61, "B": 16777215, "C": 127}, "FD FF FF FF 1F"),
            ({"A": 55, "B": 0, "C": 0}, "37 00 00"),
            ({"A": 55, "B": 127, "C": 127}, "F7 FF 0F"),
        )
        for fields, hexadecimal in cases:
            with self.subTest(fields=fields):
                self.assertEqual(encode_instruction(fields),
                                 bytes.fromhex(hexadecimal))

    def test_invalid_intermediate_fields(self):
        """Не кодировать неправильную внутреннюю команду."""
        cases = ({}, {"A": 99}, {"A": True}, {"A": 48, "B": 0},
                 {"A": 48, "B": 128, "C": 0},
                 {"A": 48, "B": 0, "C": 1024},
                 {"A": 55, "B": 0, "C": -1},
                 {"A": 55, "B": 0, "C": True},
                 {"A": 55, "B": 0, "C": 0, "D": 0})
        for fields in cases:
            with self.subTest(fields=fields):
                with self.assertRaises(AssemblyError):
                    encode_instruction(fields)

    def test_write_empty_and_full_programs(self):
        """Записать ровно команды, без заголовка или текстового оформления."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "program.bin"
            self.assertEqual(write_program([], path), 0)
            self.assertEqual(path.read_bytes(), b"")
            chunks = [bytes.fromhex(value) for _, value in SAMPLES]
            self.assertEqual(write_program(chunks, path), 15)
            self.assertEqual(path.read_bytes(), EXPECTED)


class OutputErrorTests(unittest.TestCase):
    """Проверить ошибки записи без порчи исходной программы."""

    def invoke(self, source, output):
        """Запустить CLI для проверки записи и кодов завершения."""
        return subprocess.run(
            [sys.executable, str(ROOT / "src/main.py"),
             "-i", str(source), "-o", str(output), "--test"],
            capture_output=True, text=True, encoding="utf-8",
            env=dict(os.environ, PYTHONIOENCODING="utf-8"),
        )

    def test_output_errors(self):
        """Отсутствующий каталог и каталог вместо файла дают ошибку."""
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            source = ROOT / "examples/specification.yaml"
            for output in (base, base / "missing/program.bin"):
                with self.subTest(output=output):
                    result = self.invoke(source, output)
                    self.assertEqual(result.returncode, 2)
                    self.assertEqual(result.stdout, "")
                    self.assertNotIn("Traceback", result.stderr)

    def test_input_is_not_overwritten(self):
        """Нельзя указать один файл для исходного текста и результата."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "program.yaml"
            content = (ROOT / "examples/specification.yaml").read_bytes()
            path.write_bytes(content)
            result = self.invoke(path, path)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(path.read_bytes(), content)

    def test_invalid_input_preserves_output(self):
        """При ошибке YAML не перезаписывать существующий результат."""
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "invalid.yaml"
            output = Path(directory) / "program.bin"
            source.write_text("- op: unknown", encoding="utf-8")
            output.write_bytes(b"previous result")
            result = self.invoke(source, output)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(output.read_bytes(), b"previous result")


if __name__ == "__main__":
    unittest.main()
