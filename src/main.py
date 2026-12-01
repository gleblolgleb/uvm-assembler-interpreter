"""CLI ассемблера УВМ: вариант 27, этап 1."""

import argparse
import sys

from assembler import AssemblyError, assemble_file, format_instruction


def main():
    """Принять три параметра CLI и показать поля в тестовом режиме."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-i", "--input", required=True,
                        help="путь к исходной программе YAML")
    parser.add_argument("-o", "--output", required=True,
                        help="путь к будущему двоичному файлу")
    parser.add_argument("--test", action="store_true",
                        help="вывести промежуточное представление")
    args = parser.parse_args()
    try:
        instructions = assemble_file(args.input)
    except (OSError, UnicodeError, AssemblyError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 2
    if args.test:
        for instruction in instructions:
            print(format_instruction(instruction))
    return 0


if __name__ == "__main__":
    sys.exit(main())
