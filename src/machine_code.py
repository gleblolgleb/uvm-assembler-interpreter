"""Формирование машинных команд и запись двоичного файла УВМ."""

from pathlib import Path

from assembler import AssemblyError
from specification import BYTE_ORDER, LAYOUTS, MIN_OPERAND


def encode_instruction(instruction):
    """Упаковать поля команды в байты согласно спецификации варианта 27."""
    opcode = instruction.get("A")
    if type(opcode) is not int or opcode not in LAYOUTS:
        raise AssemblyError("Неизвестный код операции во внутренней форме.")
    size, fields = LAYOUTS[opcode]
    if set(instruction) != {name for name, _, _ in fields}:
        raise AssemblyError("Неверный набор полей внутренней команды.")
    packed = 0
    for name, offset, width in fields:
        value = instruction[name]
        if type(value) is not int or not MIN_OPERAND <= value < (1 << width):
            raise AssemblyError(f"Неверное значение поля {name}.")
        packed |= value << offset
    return packed.to_bytes(size, byteorder=BYTE_ORDER)


def encode_program(instructions):
    """Преобразовать список внутренних команд в список байтовых команд."""
    return [encode_instruction(instruction) for instruction in instructions]


def write_program(chunks, filename):
    """Сохранить подряд все команды без заголовков и вернуть размер."""
    data = b"".join(chunks)
    Path(filename).write_bytes(data)
    return len(data)


def format_bytes(data):
    """Представить байты в формате 0x70, 0xF2, 0x62 из методички."""
    return ", ".join(f"0x{value:02X}" for value in data)
