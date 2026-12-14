"""Formatting invariants shared by offline translation and the installer."""

import json
import re

FORMAT = re.compile(
    r"\[img(?:[= ][^\]\r\n]+)?\].*?\[/img\]"
    r"|\[/?(?:r[12]?|center|color|b|i|u|url|img)(?:=[^\]\n]+)?\]"
    r"|%(?:[-+0-9.]*[sdf]|%)"
    r"|\{[A-Za-z_0-9:]*\}"
    r"|\r\n|\r|\n|\t",
    re.IGNORECASE | re.DOTALL,
)

# These labels are used by the game but omitted from its stock language tables.
EXTRA_KEYS = ("Grow:", "OK")


def translation_keys(stock: list[str]) -> list[str]:
    return list(dict.fromkeys((*stock, *EXTRA_KEYS)))


def english(key: str) -> str:
    return key.partition("\x1f")[0]

def check_translation(key: str, value: str) -> None:
    if not isinstance(value, str):
        raise ValueError("A translation must be a string")
    source = english(key)
    if FORMAT.findall(source) != FORMAT.findall(value):
        raise ValueError(f"Formatting mismatch for {source[:70]!r}")
    if source.strip() and not value.strip():
        raise ValueError(f"Empty translation for {source[:70]!r}")


NAME_DATA = "goblin_names.json"
_NAME = re.compile(r"[А-ЯЁ][А-Яа-яЁё]*(?:[ -][А-Яа-яЁё]+)*")


def check_name_pool(content: bytes) -> None:
    pool = json.loads(content)
    if not isinstance(pool, dict) or set(pool) != {"names", "by_names"}:
        raise ValueError("В наборе имён должны быть списки names и by_names.")
    for label, entries in pool.items():
        if not isinstance(entries, list) or not entries or not all(
            isinstance(item, str) and _NAME.fullmatch(item) for item in entries
        ):
            raise ValueError(f"Некорректный список имён: {label}")
        if len(set(entries)) != len(entries):
            raise ValueError(f"Повторяющиеся записи в списке имён: {label}")
