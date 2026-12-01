"""CLI ассемблера УВМ: вариант 27, этап 2."""

import argparse
import sys
from pathlib import Path

from assembler import AssemblyError, assemble_file
from machine_code import encode_program, format_bytes, write_program


def main():
    """Создать двоичный файл, вывести размер и тестовые байты команд."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-i", "--input", required=True,
                        help="путь к исходной программе YAML")
    parser.add_argument("-o", "--output", required=True,
                        help="путь к выходному двоичному файлу")
    parser.add_argument("--test", action="store_true",
                        help="вывести байты каждой машинной команды")
    args = parser.parse_args()
    try:
        if Path(args.input).resolve() == Path(args.output).resolve():
            raise AssemblyError("Входной и выходной файлы должны различаться.")
        instructions = assemble_file(args.input)
        chunks = encode_program(instructions)
        size = write_program(chunks, args.output)
    except (OSError, UnicodeError, AssemblyError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 2
    print(f"Размер двоичного файла: {size} байт")
    if args.test:
        for chunk in chunks:
            print(format_bytes(chunk))
    return 0


if __name__ == "__main__":
    sys.exit(main())
