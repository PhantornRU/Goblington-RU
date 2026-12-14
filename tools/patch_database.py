"""Use Russian count forms at the game's common item display entry point."""

from patch_locale import (
    BRACKET_CLOSE, BRACKET_OPEN, COMMA, ELSE, IF, PAREN_CLOSE, PAREN_OPEN,
    PERIOD, RETURN, TokenScript, russian_enabled,
)

DATABASE_SCRIPT = "v2/core/db.gdc"
DATABASE_COPY = "db_ru.gdc"
GAMEPLAY_TEXT = "ru_gameplay.gd"


def add_russian_counts(source: bytes) -> bytes:
    script = TokenScript(source)
    ru = script.literal("ru")
    loc = script.id("L")
    count = script.id("c")
    item = script.id("id")
    for line, expected in (
        (145, [loc, PERIOD, script.id("t"), PAREN_OPEN, script.id("r"), BRACKET_OPEN, script.literal("one"), BRACKET_CLOSE, PAREN_CLOSE]),
        (147, [loc, PERIOD, script.id("t"), PAREN_OPEN, script.id("r"), BRACKET_OPEN, script.literal("many"), BRACKET_CLOSE, PAREN_CLOSE]),
        (148, [script.id("item_name"), PAREN_OPEN, item, PAREN_CLOSE]),
    ):
        start, original = script.line(line)
        if original != [RETURN, *expected]:
            raise ValueError(f"The item count formatter changed at line {line}")
        script.replace(start + 1, len(expected), line, [
            script.id("GoblingtonRU"), PERIOD, script.id("ware_form"),
            PAREN_OPEN, item, COMMA, count, COMMA, *expected, PAREN_CLOSE,
            IF, *russian_enabled(script, [loc, PERIOD, script.id("lang")], ru), ELSE, *expected,
        ])
    return script.encode()
