"""Image / text -> ASCII cells for the shared board.

A pure transform: turn an image (or a text banner) into a list of paint
instructions `(row, col, char, color)` over the board's 10-colour palette, using a
brightness ramp (dark = dense glyph). It does not touch the network — the `stamp`
command feeds these cells to a real `BoardClient` as ordinary `paint` ops, so an
import converges to every connected terminal and browser like any other strokes.
"""

from __future__ import annotations

from src.canvas import PALETTE

# Dark -> dense; a black cell maps to '@', a white cell to ' '.
RAMP = " .:-=+*#%@"

# Approximate RGB for each palette name (for nearest-colour tinting).
PALETTE_RGB = {
    "white": (235, 235, 235), "red": (220, 60, 60), "green": (70, 190, 90),
    "yellow": (240, 210, 70), "blue": (70, 130, 230), "magenta": (210, 80, 200),
    "cyan": (70, 200, 210), "orange": (240, 150, 50), "pink": (240, 130, 180),
    "lime": (160, 230, 90),
}


def brightness_to_glyph(b: float) -> str:
    """Map a 0..255 brightness to a ramp glyph (0 = densest '@', 255 = blank)."""
    b = max(0.0, min(255.0, b))
    idx = round((255.0 - b) / 255.0 * (len(RAMP) - 1))
    return RAMP[idx]


def nearest_palette(rgb) -> str:
    """Nearest board-palette colour name to an (r, g, b) tuple (Euclidean)."""
    r, g, b = rgb
    best, bestd = "white", None
    for name, (pr, pg, pb) in PALETTE_RGB.items():
        d = (r - pr) ** 2 + (g - pg) ** 2 + (b - pb) ** 2
        if bestd is None or d < bestd:
            best, bestd = name, d
    return best


def _load(source):
    from PIL import Image
    if isinstance(source, (bytes, bytearray)):
        import io
        return Image.open(io.BytesIO(source))
    if hasattr(source, "size") and hasattr(source, "convert"):
        return source                       # already a PIL image
    return Image.open(source)


def image_to_cells(source, width: int = 60, color: bool = True):
    """Convert an image to ASCII paint cells.

    Returns a list of `(row, col, char, color_name)`; blank (space) cells are
    omitted so an import only paints the parts of the image that have ink.
    Cells are ~2x taller than wide, so the row count is halved to keep aspect.
    """
    img = _load(source).convert("RGB")
    iw, ih = img.size
    width = max(1, min(width, 200))
    rows = max(1, round(ih / iw * width * 0.5))
    small = img.resize((width, rows))
    gray = small.convert("L")

    cells = []
    for r in range(rows):
        for c in range(width):
            b = gray.getpixel((c, r))
            ch = brightness_to_glyph(b)
            if ch == " ":
                continue
            col_name = nearest_palette(small.getpixel((c, r))) if color else "white"
            cells.append((r, c, ch, col_name))
    return cells


def text_to_cells(text: str, height: int = 9, color: str = "cyan"):
    """Rasterize `text` into block-letter ASCII cells (a giant banner)."""
    from PIL import Image, ImageDraw, ImageFont

    size = max(8, height * 2)
    font = None
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"):
        try:
            font = ImageFont.truetype(p, size)
            break
        except OSError:
            continue
    if font is None:
        try:
            font = ImageFont.load_default(size=size)
        except TypeError:
            font = ImageFont.load_default()

    # Measure, then render black text on a white background so the letters become
    # the dense glyphs (dark) and the background stays blank.
    tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
    box = tmp.textbbox((0, 0), text, font=font)
    w, h = max(1, box[2] - box[0]), max(1, box[3] - box[1])
    img = Image.new("RGB", (w + 8, h + 8), (255, 255, 255))
    ImageDraw.Draw(img).text((4 - box[0], 4 - box[1]), text, fill=(20, 20, 20), font=font)

    cells = image_to_cells(img, width=min(120, w // 2 + len(text) * 2), color=False)
    # Recolour all inked cells to the chosen banner colour.
    return [(r, c, ch, color) for (r, c, ch, _col) in cells]
