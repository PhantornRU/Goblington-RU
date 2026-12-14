"""Build two original Cyrillic fallbacks on Goblington's 16 px font grid.

Installers ship the generated TTFs; fonttools is needed only to regenerate them.
The fonts cover Cyrillic and punctuation. The game supplies the Latin faces.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

CELL = 64
CAP_HEIGHT = 7
X_HEIGHT = 5

# One cell per native pixel at 16 px. A slash advances to the next row.
CAPITAL = {
    "А": "...#.../..###../..#.#../.#...#./.#####./.#...#./##...##",
    "Б": "######/.#...#/.#..../.####./.#...#/.#...#/#####.",
    "В": "#####./.#...#/.#...#/.####./.#...#/.#...#/#####.",
    "Г": "######/.#...#/.#..../.#..../.#..../.#..../###...",
    "Д": "..####./..#..#./..#..#./..#..#./.#...#./.#...#./#######/#.....#",
    "Е": "######/.#...#/.#..../.####./.#..../.#...#/######",
    "Ё": ".#..#./....../######/.#...#/.#..../.####./.#..../.#...#/######",
    "Ж": "##.#.##/.#.#.#./..###../...#.../..###../.#.#.#./##.#.##",
    "З": ".####./#....#/.....#/..###./.....#/#....#/.####.",
    "И": "##...##/.#...#./.#..##./.#.#.#./.##..#./.##..#./##...##",
    "Й": "..#.#../...#.../##...##/.#...#./.#..##./.#.#.#./.##..#./.##..#./##...##",
    "К": "##..##/.#..#./.#.#../.###../.#.#../.#..#./##..##",
    "Л": "..#####/..#..#./..#..#./..#..#./..#..#./.#...#./##..###",
    "М": "##...##/.##.##./.##.##./.#.#.#./.#.#.#./.#...#./##...##",
    "Н": "##...##/.#...#./.#...#./.#####./.#...#./.#...#./##...##",
    "О": ".####./#....#/#....#/#....#/#....#/#....#/.####.",
    "П": "#######/.#...#./.#...#./.#...#./.#...#./.#...#./##...##",
    "Р": "#####./.#...#/.#...#/.####./.#..../.#..../###...",
    "С": "..####/.#...#/#...../#...../#...../.#...#/..####",
    "Т": "#######/#..#..#/...#.../...#.../...#.../...#.../..###..",
    "У": "##...##/.#...#./..#.#../..#.#../...#.../...#.../.##....",
    "Ф": "..###../...#.../.#####./#..#..#/#..#..#/.#####./..###..",
    "Х": "##...##/.#...#./..#.#../...#.../..#.#../.#...#./##...##",
    "Ц": "##...##/.#...#./.#...#./.#...#./.#...#./.#...#./#######/......#",
    "Ч": "##...##/.#...#./.#...#./..####./.....#./.....#./....###",
    "Ш": "##..#..##/.#..#..#./.#..#..#./.#..#..#./.#..#..#./.#..#..#./#########",
    "Щ": "##.#.##/.#.#.#./.#.#.#./.#.#.#./.#.#.#./.#.#.#./#######/......#",
    "Ъ": "###..../#.#..../..#..../..####./..#...#/..#...#/..####.",
    "Ы": "##....##/.#.....#/.#.....#/.####..#/.#...#.#/.#...#.#/#####.##",
    "Ь": "###.../.#..../.#..../.####./.#...#/.#...#/#####.",
    "Э": "####../#...#./.....#/..####/.....#/#...#./####..",
    "Ю": "##.####./.##....#/.##....#/.##....#/.##....#/.##....#/##.####.",
    "Я": ".#####/#...#./#...#./.####./..#.#./.#..#./##.###",
}

LOWER = {
    "а": ".##./...#/.###/#..#/.###",
    "б": "..###/.#.../.###./#...#/#...#/#...#/.###.",
    "в": "###./#..#/###./#..#/###.",
    "г": "####/#..#/#.../#.../##..",
    "д": ".###../.#.#../.#.#../#..#../#####./#...#.",
    "е": ".##./#..#/###./#.../.###",
    "ё": ".#.#/..../.##./#..#/###./#.../.###",
    "ж": "#..#..#/.#.#.#./..###../.#.#.#./#..#..#",
    "з": "###./...#/.##./...#/###.",
    "и": "#...#/#..##/#.#.#/##..#/#...#",
    "й": ".#.#./..#../#...#/#..##/#.#.#/##..#/#...#",
    "к": "#..#/#.#./##../#.#./#..#",
    "л": "..###/..#.#/..#.#/.#..#/#...#",
    "м": "#...#/##.##/#.#.#/#...#/#...#",
    "н": "#..#/#..#/####/#..#/#..#",
    "о": ".##./#..#/#..#/#..#/.##.",
    "п": "####/#..#/#..#/#..#/#..#",
    "р": "..##./##..#/.#..#/.###./.#.../##...",
    "с": ".###/#.../#.../#.../.###",
    "т": "#####/#.#.#/..#../..#../.###.",
    "у": ".#..#/.#..#/.#..#/..###/#...#/.####",
    "ф": "...#.../...#.../.#####./#..#..#/#..#..#/#..#..#/.#####./...#...",
    "х": "#...#/.#.#./..#../.#.#./#...#",
    "ц": "#..#./#..#./#..#./#..#./#####/....#",
    "ч": "#..#/#..#/.###/...#/...#",
    "ш": "#.#.#/#.#.#/#.#.#/#.#.#/#####",
    "щ": "#.#.#./#.#.#./#.#.#./#.#.#./######/.....#",
    "ъ": "##.../.#.../.###./.#..#/.###.",
    "ы": "#....#/#....#/###..#/#..#.#/###..#",
    "ь": "#.../#.../###./#..#/###.",
    "э": "###./...#/.###/...#/###.",
    "ю": "#.##./##..#/##..#/##..#/#.##.",
    "я": ".###/#..#/.###/.#.#/#..#",
}

PUNCTUATION = {
    "«": ("..#.#/.#.#./#.#../.#.#./..#.#", 5),
    "»": ("#.#../.#.#./..#.#/.#.#./#.#..", 5),
    "„": ("#.#/#.#/.#.", 1),
    "“": (".#.#/#.#./#.#.", 7),
    "”": ("#.#./#.#./.#.#", 7),
    "’": ("#/#/#", 7),
    "…": ("#.#.#", 1),
    "–": ("####", 4),
    "—": ("######", 4),
    "·": ("#", 3),
    "•": ("##/##", 4),
    "×": ("#...#/.#.#./..#../.#.#./#...#", 5),
    "→": ("...#./....#/######/....#/...#.", 5),
    "№": ("##..#..##/#.#.#.#.#/#..##.#.#/#...#..##/#...#..../#...#.###/#...#....", 7),
    "↑": ("..#../.###./#.#.#/..#../..#../..#../..#..", 7),
    "↓": ("..#../..#../..#../..#../#.#.#/.###./..#..", 7),
    "(": (".##/.#./#../#../#../.#./.##", 7),
    ")": ("##./.#./..#/..#/..#/.#./##.", 7),
}


def shape(bitmap: str, top: int):
    rows = bitmap.split("/")
    pen = TTGlyphPen(None)
    ink_width = max(len(row.rstrip(".")) for row in rows)
    for y, row in enumerate(rows):
        x = 0
        y1 = (top - y) * CELL
        y0 = y1 - CELL
        while x < len(row):
            if row[x] != "#":
                x += 1
                continue
            start = x
            while x < len(row) and row[x] == "#":
                x += 1
            x0, x1 = start * CELL, x * CELL
            pen.moveTo((x0, y0))
            pen.lineTo((x0, y1))
            pen.lineTo((x1, y1))
            pen.lineTo((x1, y0))
            pen.closePath()
    return pen.glyph(), ((ink_width + 1) * CELL, 0)


def generate(destination: Path, height: int, family: str) -> None:
    cap_ascenders = {"Ё", "Й"}
    lower_ascenders = {"б", "ё", "й", "ф"}
    spec = {char: (bitmap, 9 if char in cap_ascenders else CAP_HEIGHT) for char, bitmap in CAPITAL.items()}
    spec.update({char: (bitmap, 7 if char in lower_ascenders else X_HEIGHT) for char, bitmap in LOWER.items()})
    spec.update(PUNCTUATION)
    glyphs = {".notdef": TTGlyphPen(None).glyph()}
    metrics = {".notdef": (4 * CELL, 0)}
    codes = {}
    for char, (bitmap, top) in sorted(spec.items()):
        name = f"uni{ord(char):04X}"
        glyphs[name], metrics[name] = shape(bitmap, top)
        codes[ord(char)] = name
    for char, width in (("\u00a0", 4), ("\u202f", 2)):
        name = f"uni{ord(char):04X}"
        glyphs[name] = TTGlyphPen(None).glyph()
        metrics[name] = (width * CELL, 0)
        codes[ord(char)] = name

    font = FontBuilder(16 * CELL, isTTF=True)
    font.setupGlyphOrder(list(glyphs))
    font.setupCharacterMap(codes)
    font.setupGlyf(glyphs)
    font.setupHorizontalMetrics(metrics)
    font.setupHorizontalHeader(ascent=height, descent=-4 * CELL, lineGap=0)
    font.setupNameTable({
        "familyName": family,
        "styleName": "Regular",
        "psName": family.replace(" ", "") + "-Regular",
        "uniqueFontIdentifier": family + " 1.0",
        "version": "Version 1.0",
    })
    font.setupOS2(
        version=4, sTypoAscender=height, sTypoDescender=-4 * CELL, sTypoLineGap=0,
        usWinAscent=height, usWinDescent=4 * CELL, fsSelection=0xC0,
        sCapHeight=CAP_HEIGHT * CELL, sxHeight=X_HEIGHT * CELL,
    )
    font.setupPost()
    font.font.recalcTimestamp = False
    font.font["head"].created = font.font["head"].modified = 3818534400
    font.save(destination)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    output = parser.parse_args().output
    generate(output / "cyrillic-ui.ttf", height=11 * CELL, family="Goblington RU Pixel UI")
    generate(output / "cyrillic-passage.ttf", height=12 * CELL, family="Goblington RU Pixel Passage")


if __name__ == "__main__":
    main()
