"""Безопасное чтение YAML и трансляция в промежуточное представление."""

from pathlib import Path

import yaml

from specification import COMMANDS, MIN_OPERAND


class AssemblyError(ValueError):
    """Ошибка исходного YAML или полей команды ассемблера."""


class ProgramLoader(yaml.SafeLoader):
    """Безопасный YAML-загрузчик с проверкой повторяющихся ключей."""


def construct_mapping(loader, node):
    """Построить словарь, запрещая повторные и нестроковые ключи."""
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node)
        if not isinstance(key, str):
            raise AssemblyError("Ключи команды YAML должны быть строками.")
        if key in result:
            raise AssemblyError(f"Повторяющийся ключ YAML: {key}.")
        result[key] = loader.construct_object(value_node, deep=True)
    return result


ProgramLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, construct_mapping)


def validate_fields(command, fields, number):
    """Проверить точный набор полей одной команды."""
    expected = {name for name, _, _ in fields} | {"op"}
    if set(command) != expected:
        missing = sorted(expected - set(command))
        extra = sorted(set(command) - expected)
        raise AssemblyError(
            f"Команда {number}: недостающие поля {missing}, лишние {extra}.")


def assemble_command(command, number):
    """Перевести мнемонику и операнды в словарь полей A, B, C, D."""
    if not isinstance(command, dict):
        raise AssemblyError(f"Команда {number}: ожидается объект YAML.")
    operation = command.get("op")
    if not isinstance(operation, str) or operation not in COMMANDS:
        raise AssemblyError(f"Команда {number}: неизвестная операция.")
    opcode, fields = COMMANDS[operation]
    validate_fields(command, fields, number)
    result = {"A": opcode}
    for name, field, bits in fields:
        value = command[name]
        if type(value) is not int or not MIN_OPERAND <= value < (1 << bits):
            maximum = (1 << bits) - 1
            raise AssemblyError(
                f"Команда {number}, {name}: ожидается целое 0..{maximum}.")
        result[field] = value
    return result


def assemble_text(text):
    """Разобрать YAML-программу и получить список словарей полей."""
    try:
        program = yaml.load(text, Loader=ProgramLoader)
    except yaml.YAMLError as error:
        raise AssemblyError(f"Ошибка синтаксиса YAML: {error}") from error
    if not isinstance(program, list):
        raise AssemblyError("Программа должна быть списком команд YAML.")
    return [assemble_command(command, number)
            for number, command in enumerate(program, start=1)]


def assemble_file(filename):
    """Прочитать файл UTF-8 и перевести программу во внутреннюю форму."""
    text = Path(filename).read_text(encoding="utf-8-sig")
    return assemble_text(text)


def format_instruction(instruction):
    """Получить поля в формате тестов спецификации: (A=..., B=...)."""
    fields = ", ".join(f"{name}={value}" for name, value in instruction.items())
    return "(" + fields + ")"
