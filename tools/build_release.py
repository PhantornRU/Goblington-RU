"""Build the installable ZIP from the files checked out at a release tag."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
import zipfile
from pathlib import Path

from game_pack import EXE_SHA256
from translation_rules import NAME_DATA, check_name_pool

ROOT = Path(__file__).resolve().parent.parent
FILES = (
    "README.md",
    "Install.cmd",
    "Uninstall.cmd",
    "tools/font_support.gd",
    "tools/cyrillic-ui.ttf",
    "tools/cyrillic-passage.ttf",
    f"tools/{NAME_DATA}",
    "tools/install_mod.py",
    "tools/game_pack.py",
    "tools/patch_locale.py",
    "tools/patch_speech.py",
    "tools/patch_database.py",
    "tools/ru_gameplay.gd",
    "tools/translation_rules.py",
)


def build(destination: Path) -> None:
    if destination.suffix.lower() != ".zip":
        raise ValueError("Укажите имя выходного файла с расширением .zip.")
    translations = json.loads((ROOT / "ru-values.json").read_text(encoding="utf-8"))
    values = translations["values"]
    if translations["source_sha256"] != EXE_SHA256 or not isinstance(values, list):
        raise ValueError("Словарь не соответствует версии установщика.")
    if not values or any(not isinstance(value, str) for value in values):
        raise ValueError("Словарь должен содержать список переводов.")
    check_name_pool((ROOT / "tools" / NAME_DATA).read_bytes())

    descriptor, name = tempfile.mkstemp(prefix=".goblington-ru-", dir=destination.parent)
    os.close(descriptor)
    temporary = Path(name)
    try:
        payload = [(filename, (ROOT / filename).read_bytes()) for filename in FILES]
        payload.append(("ru-values.json", json.dumps(translations, ensure_ascii=False).encode("utf-8")))
        with zipfile.ZipFile(temporary, "w") as archive:
            for filename, data in payload:
                archive.writestr(zipfile.ZipInfo(filename), data, compress_type=zipfile.ZIP_DEFLATED)
        with zipfile.ZipFile(temporary) as archive:
            if archive.testzip() is not None or archive.namelist() != [*FILES, "ru-values.json"]:
                raise ValueError("Проверка содержимого архива не прошла.")
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)

    print(f"{destination.name}: {len(values)} строк")
    with destination.open("rb") as stream:
        print(f"SHA-256 {hashlib.file_digest(stream, 'sha256').hexdigest()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    build(parser.parse_args().destination)
