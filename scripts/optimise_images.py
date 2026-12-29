"""Tidy/compress images in place. No filenames, look, logo or text change.

- WebP: cap longest side at 1600px, then heavy files (>200KB) at 1280px,
  quality 82. Only kept when smaller.
- images/oak.png (logo, shown ~72px): same image resized to 512px.
- Removes unused files and exact-duplicate copies (index.html already
  points at the identical kept file).
Run by .github/workflows/optimise-images.yml on the PR branch, or locally:
  pip install Pillow && python3 scripts/optimise_images.py
"""
import io
from pathlib import Path
from PIL import Image, ImageOps

IMAGES = Path("images")
REMOVE = [
    # unused (not referenced in index.html)
    "fensa-favicon.svg", "fensa-logo.jpg", "fensa.png", "gas-safe.png",
    "gas-safe.svg", "gas-safe.webp", "gassafe.png", "mobile-bottom-strip.webp",
    "qanw.png", "service-plastering.webp", "service-plastering-2.webp",
    "service-plastering-3.webp", "service-plastering-4.webp",
    # exact duplicates of kept files
    "service-bathrooms-8.webp",      # = service-bathrooms-6.webp
    "service-kitchens-17.webp",      # = project-norwichroad-5.webp
    "service-kitchens-20.webp",      # = project-norwichroad-4.webp
]


def save_webp(im, quality=82):
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=quality, method=6)
    return buf.getvalue()


def main():
    for name in REMOVE:
        p = IMAGES / name
        if p.exists():
            p.unlink()
            print("removed", name)
    for p in sorted(IMAGES.glob("*.webp")):
        before = p.stat().st_size
        with Image.open(p) as im:
            im = ImageOps.exif_transpose(im)
            if max(im.size) <= 1600 and before <= 250_000:
                continue
            if max(im.size) > 1600:
                im.thumbnail((1600, 1600), Image.LANCZOS)
            if im.mode not in ("RGB", "RGBA"):
                im = im.convert("RGBA" if "transparency" in im.info else "RGB")
            data = save_webp(im)
        if len(data) < before:
            p.write_bytes(data)
            print(p.name, before, "->", len(data))
    # heavy gallery images: 1280px is still above the ~900px modal display
    for p in sorted(IMAGES.glob("*.webp")):
        before = p.stat().st_size
        if before <= 200_000:
            continue
        with Image.open(p) as im:
            im = ImageOps.exif_transpose(im)
            if max(im.size) <= 1280:
                continue
            im.thumbnail((1280, 1280), Image.LANCZOS)
            if im.mode not in ("RGB", "RGBA"):
                im = im.convert("RGB")
            data = save_webp(im)
        if len(data) < before:
            p.write_bytes(data)
            print(p.name, before, "->", len(data))
    logo = IMAGES / "oak.png"
    if logo.exists():
        before = logo.stat().st_size
        with Image.open(logo) as im:
            if max(im.size) > 512:
                im = im.convert("RGBA")
                im.thumbnail((512, 512), Image.LANCZOS)
                buf = io.BytesIO()
                im.save(buf, "PNG", optimize=True)
                data = buf.getvalue()
                if len(data) < before:
                    logo.write_bytes(data)
                    print("oak.png", before, "->", len(data))


if __name__ == "__main__":
    main()
