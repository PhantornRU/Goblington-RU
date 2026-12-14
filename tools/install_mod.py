"""Install or remove the Goblington Russian localization."""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

from game_pack import CATALOG_SHA256, EXE, EXE_SHA256, GAME, LOCALE_SCRIPT, SUPPORTED_BUILDS, GamePack, sha256
from patch_database import DATABASE_COPY, DATABASE_SCRIPT, GAMEPLAY_TEXT, add_russian_counts
from patch_locale import add_russian
from patch_speech import (
    SOUND_COPY, SOUND_SCRIPT, SPEECH_COPY, SPEECH_REMAP, SPEECH_RESOURCE, SPEECH_SCRIPT,
    add_russian_speech, use_russian_speech,
)
from translation_rules import (
    NAME_DATA, catalog_digest, check_name_pool, check_translation, source_values,
    translation_id, translation_keys,
)

ROOT = Path(__file__).resolve().parent.parent
MOD_NAME = "Goblington-RU"
OWNERSHIP = "installation.json"
PREVIOUS_BUILDS = ("27053795", "26929507", "26907293")
REVISION = 10
LOCALE_COPY = "loc_ru.gdc"
CORE_FILES = (LOCALE_COPY, "font_support.gd", "ru.json")
SCRIPT_REMAPS = {
    Path(script).with_suffix(".gd.remap").name: script
    for script in (LOCALE_COPY, SOUND_COPY, DATABASE_COPY)
}
FONT_FILES = ("cyrillic-ui.ttf", "cyrillic-passage.ttf")
ADDED_FILES = {
    **dict.fromkeys(FONT_FILES, 2), NAME_DATA: 3,
    SPEECH_COPY: 6, SPEECH_REMAP: 6, SOUND_COPY: 6,
    GAMEPLAY_TEXT: 8, DATABASE_COPY: 8, **dict.fromkeys(SCRIPT_REMAPS, 8),
}
FILES = (*CORE_FILES, *ADDED_FILES, OWNERSHIP)


def plain(path: Path) -> None:
    for directory in (path, *path.parents):
        try:
            info = directory.lstat()
        except FileNotFoundError:
            continue
        if info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f"Путь перенаправлен: {directory}")


def write_atomically(path: Path, data: bytes) -> None:
    fd, name = tempfile.mkstemp(prefix=".goblington-ru-", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(data)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def apply_files(payloads: dict[Path, bytes | None]) -> int:
    originals = {path: path.read_bytes() if path.exists() else None for path in payloads}
    changed = []
    try:
        for path, data in payloads.items():
            if originals[path] == data:
                continue
            if data is None:
                path.unlink()
            else:
                write_atomically(path, data)
            changed.append(path)
    except BaseException:
        for path in reversed(changed):
            original = originals[path]
            if original is None:
                path.unlink()
            else:
                write_atomically(path, original)
        raise
    return len(changed)


def ownership(marker: Path) -> dict:
    state = json.loads(marker.read_text(encoding="utf-8"))
    if (
        not isinstance(state, dict)
        or state.get("mod") != MOD_NAME
        or state.get("build") not in (*SUPPORTED_BUILDS.values(), *PREVIOUS_BUILDS)
        or state.get("revision", 1) not in (1, 2, 3, 4, 6, 7, 8, 9, REVISION)
        or not isinstance(state.get("had_override"), bool)
    ):
        raise ValueError("Не удалось подтвердить принадлежность установленного русификатора.")
    return state


@contextmanager
def installation_lock(game: Path):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    kernel.ReleaseMutex.argtypes = (ctypes.c_void_p,)
    kernel.CloseHandle.argtypes = (ctypes.c_void_p,)
    path_digest = hashlib.sha256(os.path.normcase(str(game.resolve())).encode("utf-8")).hexdigest()
    ctypes.set_last_error(0)
    handle = kernel.CreateMutexW(None, True, f"Local\\GoblingtonRU-{path_digest}")
    error = ctypes.get_last_error()
    if not handle:
        raise ctypes.WinError(error)
    try:
        if error == 183:
            raise ValueError("Для этой папки уже запущен установщик Goblington-RU.")
        try:
            yield
        finally:
            kernel.ReleaseMutex(handle)
    finally:
        kernel.CloseHandle(handle)


def mod_configuration(game: Path, revision: int = REVISION) -> bytes:
    mod = game / MOD_NAME
    paths = {"L": mod / LOCALE_COPY, "GoblingtonRU": mod / "font_support.gd"}
    if revision >= ADDED_FILES[SOUND_COPY]:
        paths["Snd"] = mod / SOUND_COPY
    if revision >= ADDED_FILES[DATABASE_COPY]:
        paths["DB"] = mod / DATABASE_COPY
        for name in ("L", "Snd", "DB"):
            paths[name] = paths[name].with_suffix(".gd")
    config = ["", "; Goblington-RU begin", "[autoload]"]
    config.extend(
        f'{key}={json.dumps("*" + path.as_posix(), ensure_ascii=False)}'
        for key, path in paths.items()
    )
    config.extend(["; Goblington-RU end", ""])
    return "\n".join(config).encode("utf-8")


def dictionary_for(pack: GamePack) -> dict[str, str]:
    keys = translation_keys(pack.localization_keys())
    if catalog_digest(map(translation_id, keys)) != CATALOG_SHA256:
        raise ValueError("Каталог установленной игры не соответствует этой редакции.")
    package_file = ROOT / "ru-values.json"
    if package_file.is_file():
        package = json.loads(package_file.read_text(encoding="utf-8"))
        if package["source_sha256"] != EXE_SHA256 or package.get("catalog_sha256") != CATALOG_SHA256:
            raise ValueError("Словарь в комплекте предназначен для другой сборки.")
        values = package["values"]
        if not isinstance(values, list) or len(values) != len(keys):
            raise ValueError("В комплекте неполный словарь перевода.")
    else:
        values = source_values(ROOT / "translations" / "ru.json", CATALOG_SHA256)
    dictionary = dict(zip(keys, values, strict=True))
    for key, value in dictionary.items():
        check_translation(key, value)
    return dictionary


def install(game: Path) -> None:
    exe = game / EXE
    plain(exe)
    build = SUPPORTED_BUILDS.get(sha256(exe))
    if build is None:
        versions = ", ".join(SUPPORTED_BUILDS.values())
        raise ValueError(f"Эта версия перевода рассчитана на сборки Steam {versions}.")

    mod = game / MOD_NAME
    override = game / "override.cfg"
    marker = mod / OWNERSHIP
    for path in (override, mod, *(mod / name for name in FILES)):
        plain(path)
    block = mod_configuration(game)
    had_override = override.is_file()
    previous = override.read_bytes() if had_override else b""
    external = previous
    next_override = previous + block
    revision = 0
    if mod.is_dir() and marker.is_file():
        state = ownership(marker)
        revision = state.get("revision", 1)
        old_block = mod_configuration(game, revision)
        if previous.count(old_block) != 1:
            raise ValueError("Настройки загрузки были изменены. Проверьте override.cfg.")
        external = previous.replace(old_block, b"", 1)
        next_override = previous.replace(old_block, block, 1)
        had_override = state["had_override"]
        if any(not (mod / name).is_file() for name in CORE_FILES):
            raise ValueError("Установленный русификатор собран не полностью.")
    elif mod.exists() or b"; Goblington-RU begin" in previous:
        raise ValueError(f"Найдены файлы неподтверждённой установки: {mod}")

    section = ""
    for line in external.decode("utf-8-sig").splitlines():
        trimmed = line.strip()
        if trimmed.startswith("[") and trimmed.endswith("]"):
            section = trimmed[1:-1].strip()
        if section == "autoload" and re.match(r"^(?:L|GoblingtonRU|Snd|DB)\s*=", trimmed):
            raise ValueError("В override.cfg уже задан один из загрузчиков русификатора.")

    pack = GamePack(exe)
    dictionary = dictionary_for(pack)
    payloads = {
        GAMEPLAY_TEXT: (ROOT / "tools" / GAMEPLAY_TEXT).read_bytes(),
        LOCALE_COPY: add_russian(pack.read(LOCALE_SCRIPT)),
        "font_support.gd": (ROOT / "tools" / "font_support.gd").read_bytes(),
        "ru.json": (json.dumps(dictionary, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
    }
    for name in FONT_FILES:
        data = (ROOT / "tools" / name).read_bytes()
        if not data.startswith(b"\0\1\0\0"):
            raise ValueError(f"Файл шрифта повреждён: {name}")
        payloads[name] = data
    names = (ROOT / "tools" / NAME_DATA).read_bytes()
    check_name_pool(names)
    payloads[NAME_DATA] = names
    payloads[DATABASE_COPY] = add_russian_counts(pack.read(DATABASE_SCRIPT))
    payloads[SPEECH_COPY] = add_russian_speech(pack.read(SPEECH_SCRIPT))
    # Preserve the .gd class identity for preloads and cross-script autoload calls.
    for remap, compiled in {**SCRIPT_REMAPS, SPEECH_REMAP: SPEECH_COPY}.items():
        logical = mod / remap.removesuffix(".remap")
        plain(logical)
        if logical.exists():
            raise ValueError(f"Найден сторонний файл: {logical}")
        target = json.dumps((mod / compiled).as_posix(), ensure_ascii=False)
        payloads[remap] = f"[remap]\npath={target}\n".encode("utf-8")
    payloads[SOUND_COPY] = use_russian_speech(
        pack.read(SOUND_SCRIPT), (mod / SPEECH_RESOURCE).as_posix(),
    )

    if revision:
        for name, introduced in ADDED_FILES.items():
            path = mod / name
            if revision < introduced and path.exists() and path.read_bytes() != payloads[name]:
                raise ValueError(f"Найден сторонний файл: {path}")
    payloads[OWNERSHIP] = json.dumps({
        "mod": MOD_NAME, "build": build, "revision": REVISION, "had_override": had_override,
    }).encode("utf-8")

    files = {mod / name: data for name, data in payloads.items()}
    files[override] = next_override
    if revision:
        changed = apply_files(files)
    else:
        mod.mkdir()
        try:
            changed = apply_files(files)
        except BaseException:
            if not any(mod.iterdir()):
                mod.rmdir()
            raise

    if changed:
        print(f"Русификатор установлен: {len(dictionary)} строк, сборка Steam {build}, редакция {REVISION}.")
        print("В игре откройте «Настройки → Игра → Язык → Русский».")
    else:
        print("Эта редакция русификатора уже установлена.")


def uninstall(game: Path) -> None:
    mod = game / MOD_NAME
    override = game / "override.cfg"
    marker = mod / OWNERSHIP
    for path in (override, mod, marker):
        plain(path)
    if not marker.is_file():
        raise ValueError("Локальная установка Goblington-RU не найдена.")
    state = ownership(marker)
    revision = state.get("revision", 1)
    names = (*CORE_FILES, *(name for name, added in ADDED_FILES.items() if added <= revision), OWNERSHIP)
    changes = {}
    if override.is_file():
        contents = override.read_bytes()
        block = mod_configuration(game, revision)
        if contents.count(block) != 1:
            raise ValueError("Настройки загрузки были изменены. Проверьте override.cfg.")
        original = contents.replace(block, b"", 1)
        changes[override] = original if original or state["had_override"] else None
    for name in names:
        path = mod / name
        plain(path)
        changes[path] = None
    apply_files(changes)
    if not any(mod.iterdir()):
        mod.rmdir()
    print("Goblington-RU снят. Следующий запуск использует штатные языки игры.")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("install", "uninstall"))
    parser.add_argument("--game-dir", type=Path, default=GAME)
    args = parser.parse_args()
    try:
        game = args.game_dir.absolute()
        if not game.is_dir():
            raise ValueError(f"Папка игры не найдена: {game}")
        with installation_lock(game):
            if args.action == "install":
                install(game)
            else:
                uninstall(game)
    except (OSError, ValueError, KeyError) as error:
        print(f"Goblington-RU: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
