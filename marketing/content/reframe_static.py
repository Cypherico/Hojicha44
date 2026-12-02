"""Prepare 9:16 static uploads while retaining the original artwork."""

from pathlib import Path

from PIL import Image, ImageFilter, ImageOps, ImageStat

CONTENT = Path(__file__).resolve().parent


def reframe(image, *, full_bleed=False, align_top=False):
    height = image.width * 16 // 9
    top = (height - image.height) // 2
    bottom = height - image.height - top
    if top <= 0:
        raise ValueError(f"Expected artwork shorter than 9:16, got {image.size}")

    if full_bleed:
        return ImageOps.fit(image, (image.width, height), Image.Resampling.LANCZOS)
    if align_top:
        top, bottom = 0, height - image.height

    canvas = Image.new("RGB", (image.width, height))
    canvas.paste(image, (0, top))
    # Sample only the immediate boundary so headlines and footers never
    # appear in the extension. Match flat backgrounds to their edge colour.
    for rows, edge, destination in ((top, 0, 0), (bottom, image.height - 4, top + image.height)):
        if not rows:
            continue
        strip = image.crop((0, edge, image.width, edge + 4))
        stats = ImageStat.Stat(strip)
        if max(stats.stddev) < 4:
            extension = Image.new("RGB", (image.width, rows), tuple(map(round, stats.mean)))
        else:
            extension = strip.resize((image.width, rows), Image.Resampling.BICUBIC)
            extension = ImageOps.flip(extension).filter(ImageFilter.GaussianBlur(image.width * .018))
        canvas.paste(extension, (0, destination))
    return canvas


def main():
    images = sorted(CONTENT.glob("[0-9]*/*.jpg")) + sorted((CONTENT / "ads").glob("*.jpg"))
    for path in images:
        with Image.open(path) as source:
            if source.width * 16 == source.height * 9:
                continue
            image = reframe(source.convert("RGB"),
                            full_bleed=path.parent.name == "07-artisan",
                            align_top=path.parent.name == "05b-diode-challenge")
            metadata = {k: source.info[k] for k in ("icc_profile",) if k in source.info}
        temp = path.with_suffix(".tmp")
        image.save(temp, "JPEG", quality=96, subsampling=0, **metadata)
        temp.replace(path)

    cards = [
        sorted((*folder.glob("*.jpg"), *folder.glob("slide-*.png")))[0]
        for folder in sorted(CONTENT.glob("[0-9]*")) if folder.is_dir()
    ]
    width, height, gap, columns = 180, 320, 16, 8
    rows = (len(cards) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * (width + gap) + gap, rows * (height + gap) + gap), "#e8dfd1")
    for index, card in enumerate(cards):
        with Image.open(card) as image:
            thumbnail = image.convert("RGB").resize((width, height), Image.Resampling.LANCZOS)
        sheet.paste(thumbnail, (gap + index % columns * (width + gap),
                                gap + index // columns * (height + gap)))
    sheet.save(CONTENT / "feed-preview.jpg", quality=94, subsampling=0)


if __name__ == "__main__":
    main()
