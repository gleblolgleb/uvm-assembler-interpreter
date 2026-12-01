"""Спецификация полей команд УВМ варианта 27."""

MIN_OPERAND = 0
REGISTER_BITS = 7
CONSTANT_BITS = 10
OFFSET_BITS = 6
ADDRESS_BITS = 24

COMMANDS = {
    "load_const": (48, (
        ("register", "B", REGISTER_BITS),
        ("value", "C", CONSTANT_BITS),
    )),
    "read_memory": (57, (
        ("base_register", "B", REGISTER_BITS),
        ("target_register", "C", REGISTER_BITS),
        ("offset", "D", OFFSET_BITS),
    )),
    "write_memory": (61, (
        ("address", "B", ADDRESS_BITS),
        ("source_register", "C", REGISTER_BITS),
    )),
    "popcnt": (55, (
        ("target_register", "B", REGISTER_BITS),
        ("source_register", "C", REGISTER_BITS),
    )),
}

BYTE_ORDER = "little"
LAYOUTS = {
    48: (3, (("A", 0, 6), ("B", 6, 7), ("C", 13, 10))),
    57: (4, (("A", 0, 6), ("B", 6, 7), ("C", 13, 7), ("D", 20, 6))),
    61: (5, (("A", 0, 6), ("B", 6, 24), ("C", 30, 7))),
    55: (3, (("A", 0, 6), ("B", 6, 7), ("C", 13, 7))),
}
