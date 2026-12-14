"""Read the resources used by the Goblington Reborn localization."""

from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

STEAM = Path(r"G:\Program Files (x86)\Steam\steamapps")
GAME = STEAM / "common" / "Goblington" / "Goblington"
EXE = "Goblington.exe"
BUILD = "27367707"
CATALOG_SHA256 = "f01c9039450d3253c8146e27040ab83a658839cfddb4090ab544e96407ab3c5b"
EXE_SHA256 = "b5be9491e9ac43d4e4a52e14a2ba95672a9b9312524f2e4b0fd47620034e7661"
SUPPORTED_BUILDS = {
    EXE_SHA256: BUILD,
    "a5d846a66cc089842200029febda5922a492ef29c0ff5283306a2f464057b43f": "27362740",
}
LANGUAGE_PATH = "v2/data/lang"
LOCALE_SCRIPT = "v2/core/loc.gdc"


class GamePack:
    def __init__(self, exe: Path):
        self.exe = Path(exe)
        self.entries = {}
        with self.exe.open("rb") as source:
            file_size = self.exe.stat().st_size
            if source.read(2) != b"MZ":
                raise ValueError("Windows executable expected")
            source.seek(0x3C)
            pe = struct.unpack("<I", source.read(4))[0]
            source.seek(pe)
            sig, machine, count, _, _, _, optional, _ = struct.unpack("<4sHHIIIHH", source.read(24))
            if sig != b"PE\0\0" or machine != 0x8664 or not 1 <= count <= 96:
                raise ValueError("Unsupported Goblington executable")
            source.seek(optional, 1)
            section_format = struct.Struct("<8s6I2HI")
            for _ in range(count):
                section = section_format.unpack(source.read(section_format.size))
                if section[0].rstrip(b"\0") == b"pck":
                    section_length, base = section[3:5]
                    break
            else:
                raise ValueError("The executable has no embedded resource pack")
            if base <= pe or base + section_length > file_size:
                raise ValueError("The resource pack does not fit in the executable")
            source.seek(base)
            header = struct.unpack("<4s5I2Q", source.read(40))
            magic, version, major, minor, patch, flags, data, index = header
            if (magic, version, major, minor, patch, flags) != (b"GDPC", 4, 4, 7, 1, 2):
                raise ValueError("Expected the unencrypted Godot 4.7.1 resource pack")
            if not 40 <= data < index < section_length:
                raise ValueError("Invalid resource pack offsets")
            source.seek(base + index)
            count = struct.unpack("<I", source.read(4))[0]
            if count > 100_000:
                raise ValueError("Invalid resource count")
            for _ in range(count):
                length = struct.unpack("<I", source.read(4))[0]
                if not 1 <= length <= 4096:
                    raise ValueError("Invalid resource path length")
                path = source.read(length).rstrip(b"\0").decode("utf-8")
                offset, size, digest, file_flags = struct.unpack("<QQ16sI", source.read(36))
                if path in self.entries or file_flags or data + offset + size > index:
                    raise ValueError(f"Unsupported resource entry: {path}")
                self.entries[path] = (base + data + offset, size, digest)
            if source.tell() > base + section_length:
                raise ValueError("The resource index extends past the pack")

    def read(self, path: str) -> bytes:
        offset, size, digest = self.entries[path]
        with self.exe.open("rb") as source:
            source.seek(offset)
            data = source.read(size)
        if len(data) != size or hashlib.md5(data).digest() != digest:
            raise ValueError(f"Resource checksum mismatch: {path}")
        return data

    def localization_keys(self) -> list[str]:
        keys = {}
        for language in ("zh", "de"):
            dictionary = json.loads(self.read(f"{LANGUAGE_PATH}/{language}.json"))
            if not isinstance(dictionary, dict) or not all(isinstance(value, str) for value in dictionary.values()):
                raise ValueError(f"Invalid {language} localization dictionary")
            keys.update(dict.fromkeys(dictionary))
        return list(keys)


def sha256(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()
