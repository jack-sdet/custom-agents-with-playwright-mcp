"""
Shared C# code-generation utilities.
"""

import re
from typing import Set


# C# reserved keywords (subset relevant for identifier collisions)
CS_RESERVED: Set[str] = {
    "abstract", "as", "base", "bool", "break", "byte", "case", "catch", "char",
    "checked", "class", "const", "continue", "decimal", "default", "delegate",
    "do", "double", "else", "enum", "event", "explicit", "extern", "false",
    "finally", "fixed", "float", "for", "foreach", "goto", "if", "implicit",
    "in", "int", "interface", "internal", "is", "lock", "long", "namespace",
    "new", "null", "object", "operator", "out", "override", "params", "private",
    "protected", "public", "readonly", "ref", "return", "sbyte", "sealed", "short",
    "sizeof", "stackalloc", "static", "string", "struct", "switch", "this", "throw",
    "true", "try", "typeof", "uint", "ulong", "unchecked", "unsafe", "ushort",
    "using", "virtual", "void", "volatile", "while", "page",
}


def sanitize_csharp(name: str, *, pascal: bool = True) -> str:
    """Avoid C# reserved words & ensure leading char is a valid identifier."""
    if not name:
        return "Element" if pascal else "element"
    if name[0].isdigit():
        name = "_" + name
    if name.lower() in CS_RESERVED:
        name = "@" + name if not pascal else name + "_"
    return name
