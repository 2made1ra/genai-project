from functools import cache, lru_cache
from importlib.resources import files
from itertools import groupby
from zlib import decompress

from rich.color import Color
from rich.style import Style
from rich.text import Text

_WIDTH, _HEIGHT = 64, 48
_FRAMES_PER_SCENE = 40
_SCENES = {
    name: index
    for index, name in enumerate(
        ("order", "brew", "idle", "think", "menu", "clear", "confirm", "decline", "success", "error")
    )
}
_MASCOT_WIDTH = 21
_PROP_COLUMN = 13
_MASCOT_HAT = ("      /\\", "     / *\\_")
_HAT = Style(color="#bbaed1")
_FACE = Style(color="#eac39c")
_BEARD = Style(color="#e3d8c9")
_ROBE = Style(color="#bca99d")
_MASCOT_STYLES = (_HAT, _HAT, _HAT, _FACE, _BEARD, _ROBE)
_MASCOT_POSES = {
    "idle": (
        Style(color="#e7b575"),
        (
            "  __/_____\\__    .",
            "     {o^o}       |",
            "    /{~~~}\\_____/|",
            "   /__\\V/__\\     |",
        ),
        (
            "  __/_____\\__",
            "     {-^-}       |",
            "    /{~~~}\\_____/|",
            "   /__\\V/__\\     |",
        ),
    ),
    "working": (
        Style(color="#f4be72"),
        (
            "  __/_____\\__     *",
            "     {o^o}      +/",
            "    /{~~~}\\_____/  .",
            "   /__\\V/",
        ),
        (
            "  __/_____\\__  .",
            "     {o^o}    * --+",
            "    /{~~~}\\_____/ .",
            "   /__\\V__/",
        ),
    ),
    "think": (
        Style(color="#e2c691"),
        (
            "  __/_____\\__   .-.",
            "     {o.o}     ( o )",
            "    /{~~~}\\____/'-'",
            "   /__\\V/    \\__/\\__/",
        ),
        (
            "  __/_____\\__  .-.",
            "     {-^o}    ( o )",
            "    /{~~~}\\___/'-'",
            "   /__\\V__\\  \\_/\\___/",
        ),
    ),
    "menu": (
        Style(color="#a6d7af"),
        (
            "  __/_____\\__ +-----+",
            "     {o^o}    |.- --|",
            "    /{~~~}\\__/|.- --|",
            "   /__\\V/     +-----+",
        ),
        (
            "  __/_____\\__ .-----.",
            "     {o^o}    |-- .-|",
            "    /{~~~}\\__=|.- --|",
            "   /__\\V__\\   '-----'",
        ),
    ),
    "brew": (
        Style(color="#f3aa80"),
        (
            "  __/_____\\__     )",
            "     {o^o}       ( (",
            "    /{~~~}\\_   .---.",
            "   /__\\V/   \\__\\___/)",
        ),
        (
            "  __/_____\\__    (",
            "     {-^o}       ) )",
            "    /{~~~}\\___ .---.",
            "   /__\\V/    \\_\\___/)",
        ),
    ),
    "order": (
        Style(color="#add0e4"),
        (
            "  __/_____\\__   .-.",
            "     {o.o}     /   \\",
            "    /{~~~}\\___[=====]",
            "   /__\\V/     \\_#_#/",
        ),
        (
            "  __/_____\\__  .--.",
            "     {-^o}    /    \\",
            "    /{~~~}\\__[=====]",
            "   /__\\V__\\  \\#_#_/",
        ),
    ),
    "clear": (
        Style(color="#d9b28a"),
        (
            "  __/_____\\__  \\",
            "     {>^<}      \\  .",
            "    /{~~~}\\______\\",
            "   /__\\V/         >==",
        ),
        (
            "  __/_____\\__    \\",
            "     {>^<}     .  \\",
            "    /{~~~}\\________\\",
            "   /__\\V__\\        >#",
        ),
    ),
    "confirm": (
        Style(color="#efd08e"),
        (
            "  __/_____\\__  .---.",
            "     {o?o}     |y/n|",
            "    /{~~~}\\____|___|",
            "   /__\\V/       '-'",
        ),
        (
            "  __/_____\\__   .---.",
            "     {o^o}      |y/n|",
            "    /{~~~}\\____>|___|",
            "   /__\\V__\\      '-'",
        ),
    ),
    "decline": (
        Style(color="#e4adad"),
        (
            "  __/_____\\__   .--.",
            "     {-.-}      |xx|",
            "    /{~~~}\\_____|__|",
            "   /__\\V/    /",
        ),
        (
            "  __/_____\\__",
            "     {-.-}     .--.",
            "    /{~~~}\\___ |xx|",
            "   /__\\V__\\  \\_|__|",
        ),
    ),
    "success": (
        Style(color="#a9dda8"),
        (
            "  __/_____\\__  *   +",
            "  \\  {^v^}   /  .-.",
            "   \\_{~~~}__/  ( v )",
            "   /__\\V__\\     '-'",
        ),
        (
            "  __/_____\\__    *",
            "  _\\ {^v^} /_  + .-.",
            "    \\{~~~}/     ( v )",
            "   /__\\V__\\      '-'",
        ),
    ),
    "error": (
        Style(color="#f4a38b"),
        (
            "  __/_____\\__    /\\",
            "     {O!O}      /! \\",
            "    /{~~~}\\____/____\\",
            "   /__\\V__\\    .  .",
        ),
        (
            "  __/_____\\__   /\\",
            "  /  {O!O}  \\  / !\\",
            " /___{~~~}___\\/____\\",
            "   /__\\V__\\      .",
        ),
    ),
}


@cache
def _art_data() -> tuple[int, bytes, tuple[Color, ...]]:
    """Load and cache the portrait palette and indexed frame bytes."""
    data = decompress(files("moka.terminal").joinpath("portrait.bin").read_bytes())
    palette_end = 1 + 3 * (data[0] + 1)
    rgb = [tuple(data[start:start + 3]) for start in range(1, palette_end, 3)]
    colors = tuple(Color.from_rgb(*color) for color in rgb)
    return palette_end, data, colors


@cache
def _pixel_style(top: int, bottom: int) -> Style:
    """Map two vertical pixel colors onto the foreground and background."""
    _, _, colors = _art_data()
    return Style(color=colors[top] if top != bottom else None, bgcolor=colors[bottom])


def _samples(source_size: int, output_size: int) -> list[int]:
    """Find the source pixel nearest the center of each output sample."""
    return [(2 * index + 1) * source_size // (2 * output_size) for index in range(output_size)]


def _pixels(frame: bytes, width: int, height: int) -> Text:
    """Render pairs of pixel rows as colored half-block terminal cells."""
    result = Text()
    columns = _samples(_WIDTH, width)
    scanlines = _samples(_HEIGHT, height * 2)
    pairs = zip(scanlines[::2], scanlines[1::2], strict=True)
    for row, (upper, lower) in enumerate(pairs):
        if row > 0:
            result.append("\n")
        cells = ((frame[upper * _WIDTH + x], frame[lower * _WIDTH + x]) for x in columns)
        for (top, bottom), run in groupby(cells):
            glyph = " " if top == bottom else "▀"
            result.append(glyph * len(list(run)), style=_pixel_style(top, bottom))
    return result


@lru_cache(maxsize=96)
def _render_frame(index: int, width: int, height: int) -> Text:
    """Decode one indexed frame at the requested size and cache the result."""
    offset, data, _ = _art_data()
    size = _WIDTH * _HEIGHT
    start = offset + index * size
    frame = data[start:start + size]
    return _pixels(frame, width, height)


def portrait(scene: str, tick: int, width: int, height: int) -> Text:
    """Fit a scene frame into the available cells while preserving its proportions."""
    if width < 1 or height < 1:
        return Text()
    aspect = _HEIGHT / (2 * _WIDTH)
    columns = max(1, min(width, _WIDTH, round(height / aspect)))
    rows = max(1, min(height, round(columns * aspect)))
    index = _SCENES.get(scene, _SCENES["idle"]) * _FRAMES_PER_SCENE + tick % _FRAMES_PER_SCENE
    return _render_frame(index, columns, rows).copy()


def mascot(scene: str, tick: int) -> list[Text]:
    """Pick and color one of the ASCII poses for the current animation tick."""
    accent, first_pose, second_pose = _MASCOT_POSES[scene]
    if scene == "idle":
        alternate = 35 <= tick % _FRAMES_PER_SCENE < 38
    else:
        stride = 20 if scene in {"menu", "brew", "order", "clear"} else 8
        alternate = tick // stride % 2 == 1
    lines = (*_MASCOT_HAT, *(second_pose if alternate else first_pose))
    return [
        Text(line[:_PROP_COLUMN].ljust(_PROP_COLUMN), style=style)
        .append(line[_PROP_COLUMN:].ljust(_MASCOT_WIDTH - _PROP_COLUMN), accent)
        for line, style in zip(lines, _MASCOT_STYLES, strict=True)
    ]
