"""Draw the NoNews icon ("horizon": a teal dot above an ink line) at every size the app needs.

Run from app/:  uv run --with pillow python scripts/make-icons.py
"""

from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "assets" / "images"
PAPER, INK, TEAL = (244, 241, 234), (28, 43, 51), (47, 93, 98)
LIGHT_TEAL = (111, 163, 168)  # the dot on dark backgrounds
SS = 4  # draw larger, then downsample, for smooth edges


def mark(size: int, scale: float, dot, line, background=None) -> Image.Image:
    """The mark centred on a size x size canvas. scale=1.0 is the full-bleed app icon."""
    big = size * SS
    img = Image.new("RGBA", (big, big), (*background, 255) if background else (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def box(x0, y0, x1, y1):  # coordinates on a 1024 grid, scaled about the centre
        c = 512
        return [round((c + (v - c) * scale) * big / 1024) for v in (x0, y0, x1, y1)]

    d.ellipse(box(412, 300, 612, 500), fill=dot)
    d.rounded_rectangle(box(232, 600, 792, 652), radius=round(26 * scale * big / 1024), fill=line)
    return img.resize((size, size), Image.Resampling.LANCZOS)


def main() -> None:
    mark(1024, 1.0, TEAL, INK, PAPER).convert("RGB").save(OUT / "icon.png")
    mark(48, 1.0, TEAL, INK, PAPER).save(OUT / "favicon.png")
    # Android adaptive icon: launchers crop to a circle or squircle, so the mark shrinks into
    # the safe zone; the background layer is plain paper.
    mark(512, 0.8, TEAL, INK).save(OUT / "android-icon-foreground.png")
    Image.new("RGB", (512, 512), PAPER).save(OUT / "android-icon-background.png")
    mark(432, 0.8, (255, 255, 255), (255, 255, 255)).save(OUT / "android-icon-monochrome.png")
    # Splash: the mark alone, on the splash background colour set in app.json.
    mark(512, 1.0, TEAL, INK).save(OUT / "splash-icon.png")
    mark(512, 1.0, LIGHT_TEAL, PAPER).save(OUT / "splash-icon-dark.png")
    # Android status-bar icon for the daily digest: all white on transparency, 96x96.
    mark(96, 1.15, (255, 255, 255), (255, 255, 255)).save(OUT / "notification-icon.png")


if __name__ == "__main__":
    main()
