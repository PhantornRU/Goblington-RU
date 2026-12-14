"""Generate a Russian-aware copy of the installed localization script."""

from __future__ import annotations

import struct
from compression import zstd

U32 = struct.Struct("<I")
PAIR = struct.Struct("<II")
IDENTIFIER = 2
LITERAL = 3
EQUAL_EQUAL = 8
NOT_EQUAL = 9
AND = 10
OR = 11
NOT = 12
ASSIGN = 28
RETURN = 48
VAR = 70
IF = 40
ELIF = 41
ELSE = 42
BRACKET_OPEN = 73
BRACKET_CLOSE = 74
BRACE_CLOSE = 76
PAREN_OPEN = 77
PAREN_CLOSE = 78
COMMA = 79
PERIOD = 81
COLON = 84


class TokenScript:
    def __init__(self, source: bytes):
        self.header = source[:8]
        if self.header != b"GDSC" + U32.pack(101):
            raise ValueError("Unexpected localization script tokenizer version")
        size = U32.unpack_from(source, 8)[0]
        buffer = zstd.decompress(source[12:]) if size else source[12:]
        if size and len(buffer) != size:
            raise ValueError("Localization script size mismatch")
        ids, constants, positions, tokens = struct.unpack_from("<4I", buffer)
        at = 16
        self.identifiers = []
        for _ in range(ids):
            length = U32.unpack_from(buffer, at)[0] * 4
            at += 4
            name = bytes(b ^ 0xB6 for b in buffer[at:at + length]).decode("utf-32-le")
            self.identifiers.append(name)
            at += length
        self.constants = []
        for _ in range(constants):
            start = at
            flags = U32.unpack_from(buffer, at)[0]
            at += 4
            kind = flags & 255
            if kind in (4, 21):
                length = U32.unpack_from(buffer, at)[0]
                at += 4 + ((length + 3) & ~3)
            elif kind in (1, 2, 3):
                at += 8 if flags & 65536 else 4
            elif kind != 0:
                raise ValueError(f"Unexpected localization constant type {kind}")
            self.constants.append(buffer[start:at])
        length = positions * PAIR.size
        self.lines = list(PAIR.iter_unpack(buffer[at:at + length]))
        at += length
        self.columns = list(PAIR.iter_unpack(buffer[at:at + length]))
        at += length
        self.tokens = []
        for _ in range(tokens):
            width = 4 if buffer[at] & 128 else 1
            word = int.from_bytes(buffer[at:at + width], "little") & ~128
            line = U32.unpack_from(buffer, at + width)[0]
            self.tokens.append((word, line))
            at += width + 4
        if at != len(buffer):
            raise ValueError("Localization script token data is incomplete")

    def id(self, name: str) -> int:
        if name not in self.identifiers:
            self.identifiers.append(name)
        return (self.identifiers.index(name) << 8) | IDENTIFIER

    def literal(self, text: str) -> int:
        encoded = text.encode("utf-8")
        padding = bytes((-len(encoded)) % 4)
        constant = PAIR.pack(4, len(encoded)) + encoded + padding
        if constant not in self.constants:
            self.constants.append(constant)
        return (self.constants.index(constant) << 8) | LITERAL

    def line(self, number: int) -> tuple[int, list[int]]:
        positions = [i for i, (_, line) in enumerate(self.tokens) if line == number]
        if not positions or positions != list(range(positions[0], positions[-1] + 1)):
            raise ValueError(f"Expected one statement at localization line {number}")
        return positions[0], [self.tokens[i][0] for i in positions]

    def replace(self, offset: int, length: int, line: int, new: list[int]) -> None:
        end = offset + length
        shift = len(new) - length
        self.tokens[offset:end] = [(word, line) for word in new]
        for locations in (self.lines, self.columns):
            for index, (token, position) in enumerate(locations):
                if offset < token < end:
                    raise ValueError("A localization edit crossed a token position marker")
                if token >= end:
                    locations[index] = token + shift, position

    def encode(self) -> bytes:
        result = bytearray(struct.pack("<4I", len(self.identifiers), len(self.constants), len(self.lines), len(self.tokens)))
        for name in self.identifiers:
            encoded = name.encode("utf-32-le")
            result.extend(U32.pack(len(encoded) // 4))
            result.extend(b ^ 0xB6 for b in encoded)
        for constant in self.constants:
            result.extend(constant)
        for locations in (self.lines, self.columns):
            for token, position in locations:
                result.extend(PAIR.pack(token, position))
        for word, line in self.tokens:
            if word & 127:
                result.extend(U32.pack(word | 128))
            else:
                result.append(word)
            result.extend(U32.pack(line))
        return self.header + U32.pack(len(result)) + zstd.compress(result)


def russian_enabled(script: TokenScript, language: list[int], russian: int) -> list[int]:
    return [
        *language, EQUAL_EQUAL, russian, AND,
        script.id("is_instance_valid"), PAREN_OPEN, script.id("GoblingtonRU"), PAREN_CLOSE,
    ]


def add_name_display(script: TokenScript, russian: int) -> None:
    def call(name: str, value: int) -> list[int]:
        return [
            script.id("GoblingtonRU"), PERIOD, script.id("names"), PERIOD, script.id(name),
            PAREN_OPEN, value, PAREN_CLOSE,
        ]

    enabled = russian_enabled(script, [script.id("lang")], russian)
    en = script.id("en")
    s = script.id("s")
    v_zh = script.literal("zh")

    # Ownership of a generated-looking name can change after a manual rename.
    line = 300
    start, original = script.line(line)
    got = script.id("got")
    if original != [got, ASSIGN, script.id("_zh_cache"), PERIOD, script.id("get"), PAREN_OPEN, en, PAREN_CLOSE]:
        raise ValueError("The localization cache read has changed")
    _, following = script.line(301)
    if len(following) != 5 or following[:3] != [IF, got, NOT_EQUAL] or following[-1] != COLON:
        raise ValueError("The localization cache guard has changed")
    null = following[3]
    if null & 127 != LITERAL or script.constants[null >> 8] != U32.pack(0):
        raise ValueError("Expected a null guard for the localization cache")
    script.replace(start + len(original), 0, line, [
        IF, NOT, PAREN_OPEN, *enabled, AND, *call("may_have_name", en), PAREN_CLOSE, ELSE, null,
    ])

    line = 360
    start, original = script.line(line)
    vanilla = [
        script.id("name_zh"), PAREN_OPEN, s, PAREN_CLOSE,
        IF, script.id("lang"), EQUAL_EQUAL, v_zh, ELSE,
        script.id("_name_de"), PAREN_OPEN, s, PAREN_CLOSE,
    ]
    if original != [VAR, script.id("gn"), COLON, ASSIGN, *vanilla]:
        raise ValueError("The generated-name expression has changed")
    script.replace(start + 4, len(vanilla), line, [
        *call("display", s), IF, *enabled, ELSE, PAREN_OPEN, *vanilla, PAREN_CLOSE,
    ])

    line = 421
    start, original = script.line(line)
    if original != [IF, script.id("_cjk"), PERIOD, script.id("search"), PAREN_OPEN, s, PAREN_CLOSE, NOT_EQUAL, null, COLON]:
        raise ValueError("The inline-name guard has changed")
    script.replace(start + len(original) - 1, 0, line, [OR, *enabled])

    line = 422
    start, original = script.line(line)
    vanilla = [script.id("_fix_names"), PAREN_OPEN, s, PAREN_CLOSE]
    if original != [VAR, script.id("fixed"), COLON, ASSIGN, *vanilla]:
        raise ValueError("The inline-name lookup has changed")
    script.replace(start + 4, len(vanilla), line, [
        *call("mentions", s), IF, *enabled, ELSE, *vanilla,
    ])

    line = 716
    start, original = script.line(line)
    if original != [RETURN, s]:
        raise ValueError("The formatted dialogue return has changed")
    script.replace(start + 1, 1, line, [*call("mentions", s), IF, *enabled, ELSE, s])


def localize_gameplay_text(script: TokenScript, russian: int) -> None:
    lang = script.id("lang")

    line = 596
    start, original = script.line(line)
    s = script.id("s")
    if original != [RETURN, s]:
        raise ValueError("The babble fallback has changed")
    script.replace(start + 1, 1, line, [
        script.id("GoblingtonRU"), PERIOD, script.id("babble"),
        PAREN_OPEN, script.id("z"), PAREN_OPEN, s, PAREN_CLOSE, PAREN_CLOSE,
        IF, *russian_enabled(script, [lang], russian), ELSE, s,
    ])

    line = 288
    start, original = script.line(line)
    de = [IF, lang, EQUAL_EQUAL, script.literal("de"), ELSE, s]
    if original[-len(de):] != de:
        raise ValueError("The decimal formatter has changed")
    script.replace(start + len(original) - 2, 0, line, [OR, lang, EQUAL_EQUAL, russian])

    line = 398
    start, original = script.line(line)
    colon = script.literal("：")
    if original[-2:] != [colon, PAREN_CLOSE]:
        raise ValueError("The translation punctuation fallback has changed")
    script.replace(start + len(original) - 2, 1, line, [
        PAREN_OPEN, script.literal(":"), IF, lang, EQUAL_EQUAL, russian, ELSE, colon, PAREN_CLOSE,
    ])


def add_russian(source: bytes) -> bytes:
    script = TokenScript(source)
    russian = script.literal("ru")
    for line, field, end, added in (
        (16, "CODES", BRACKET_CLOSE, [COMMA, russian]),
        (17, "NAMES", BRACE_CLOSE, [COMMA, russian, COLON, script.literal("Русский")]),
        (23, "TABLE_LANGS", BRACKET_CLOSE, [COMMA, russian]),
    ):
        start, original = script.line(line)
        if original[1] != script.id(field) or original[-1] != end:
            raise ValueError(f"The {field} declaration has changed")
        script.replace(start + len(original) - 1, 0, line, added)

    line = 127
    start, original = script.line(line)
    base_path = script.literal("res://v2/data/lang/%s.json")
    if len(original) != 7 or original[1] != script.id("path") or original[4] != base_path:
        raise ValueError("The localization dictionary path has changed")
    external = [
        script.id("OS"), PERIOD, script.id("get_executable_path"), PAREN_OPEN, PAREN_CLOSE,
        PERIOD, script.id("get_base_dir"), PAREN_OPEN, PAREN_CLOSE,
        PERIOD, script.id("path_join"), PAREN_OPEN,
        script.literal("Goblington-RU/ru.json"), PAREN_CLOSE,
    ]
    expression = external + [IF, script.id("lang"), EQUAL_EQUAL, russian, ELSE] + original[4:]
    script.replace(start + 4, len(original) - 4, line, expression)

    line = 257
    start, original = script.line(line)
    if original != [ELIF, script.id("lang"), EQUAL_EQUAL, script.literal("zh"), COLON]:
        raise ValueError("The localized dialogue branch has changed")
    script.replace(start + 4, 0, line, [OR, script.id("lang"), EQUAL_EQUAL, russian])
    add_name_display(script, russian)
    localize_gameplay_text(script, russian)
    return script.encode()
