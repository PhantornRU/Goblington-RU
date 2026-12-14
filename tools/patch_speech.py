"""Connect Russian letters to the game's installed voice banks."""

from patch_locale import (
    ASSIGN, BRACE_CLOSE, COLON, COMMA, PAREN_CLOSE, PAREN_OPEN, TokenScript,
)

SPEECH_SCRIPT = "v2/data/speech.gdc"
SOUND_SCRIPT = "v2/core/snd.gdc"
SPEECH_COPY = "speech_ru.gdc"
SPEECH_RESOURCE = "speech_ru.gd"
SPEECH_REMAP = f"{SPEECH_RESOURCE}.remap"
SOUND_COPY = "snd_ru.gdc"

CONST = 57
PRELOAD = 64
BRACE_OPEN = 75

# These letters select samples in the original banks. Ъ and Ь are silent.
RUSSIAN_SAMPLES = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e",
    "ё": "o", "ж": "j", "з": "z", "и": "i", "й": "y", "к": "k",
    "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r",
    "с": "s", "т": "t", "у": "u", "ф": "f", "х": "h", "ц": "c",
    "ч": "q", "ш": "w", "щ": "x", "ы": "y", "э": "e", "ю": "u",
    "я": "a",
}


def add_russian_speech(source: bytes) -> bytes:
    script = TokenScript(source)
    line = 22
    start, original = script.line(line)
    if original[:5] != [CONST, script.id("SAME"), COLON, ASSIGN, BRACE_OPEN] or original[-1] != BRACE_CLOSE:
        raise ValueError("The speech alphabet declaration has changed")

    pairs = []
    for letter, sample in RUSSIAN_SAMPLES.items():
        key = script.literal(letter)
        if key in original:
            raise ValueError("The speech alphabet already contains a Russian letter")
        pairs.extend((COMMA, key, COLON, script.literal(sample)))
    script.replace(start + len(original) - 1, 0, line, pairs)
    return script.encode()


def use_russian_speech(source: bytes, speech_path: str) -> bytes:
    script = TokenScript(source)
    line = 1028
    start, original = script.line(line)
    if original != [
        CONST, script.id("SPEECH"), COLON, ASSIGN, PRELOAD, PAREN_OPEN,
        script.literal("res://v2/data/speech.gd"), PAREN_CLOSE,
    ]:
        raise ValueError("The sound controller's speech preload has changed")
    script.replace(start + 6, 1, line, [script.literal(speech_path)])
    return script.encode()
