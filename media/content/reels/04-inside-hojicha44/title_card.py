"""Add the Inside Hojicha44 title card to a rendered assembly sequence."""

import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageColor, ImageDraw, ImageFont

SIZE = (1080, 1920)
FPS = 24
BODY_FRAMES = 288
TITLE_FRAMES = 48
FADE_FRAMES = 7
DARK = "#202e28"
COPPER = "#edab76"
CREAM = "#f3e7d3"
MUTED = "#a9b8ae"


def ease(value):
    value = min(1, max(0, value))
    return value * value * (3 - 2 * value)


def write_score(path):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "01-layout-to-copper"))
    from score import audio

    phrases = (
        (.42, (50, 57, 66), .43),
        (3.43, (47, 57), .36),
        (5.46, (64,), .25),
        (7.65, (43, 62), .35),
        (10.10, (50, 57, 66), .40),
    )
    audio(path, (BODY_FRAMES + TITLE_FRAMES) / FPS, phrases,
          softness=1.1, room=.06, peak=.205)


def add_title(body_dir, output):
    fonts = Path("/System/Library/Fonts")
    serif = ImageFont.truetype(str(fonts / "NewYork.ttf"), 145)
    mono = ImageFont.truetype(str(fonts / "Menlo.ttc"), 28)
    def card(time):
        frame = Image.new("RGB", SIZE, DARK)
        draw = ImageDraw.Draw(frame)
        labels = (
            ("HOJICHA44  /  DESIGN LOG", 76, 640, mono, COPPER, .10),
            ("Inside", 70, 700, serif, CREAM, .20),
            ("Hojicha44", 70, 870, serif, CREAM, .30),
            ("EXPLODED ASSEMBLY", 76, 1148, mono, MUTED, .66),
        )
        for value, x, y, font, color, delay in labels:
            visible = ease((time - delay) / .42)
            rgb = tuple(round(a + (b - a) * visible)
                        for a, b in zip(ImageColor.getrgb(DARK), ImageColor.getrgb(color)))
            draw.text((x, y + round(15 * (1 - visible))), value, font=font, fill=rgb, anchor="lt")
        rule = ease((time - .52) / .35)
        if rule:
            draw.line((76, 1105, 76 + round(364 * rule), 1105), fill=COPPER, width=3)
        return frame

    body = [body_dir / f"{index:04d}.png" for index in range(1, BODY_FRAMES + 1)]
    if not all(frame.is_file() for frame in body):
        raise ValueError("Expected 288 numbered assembly frames")
    with tempfile.TemporaryDirectory(prefix="hojicha-title-") as work:
        sequence = Path(work)
        background = Image.new("RGB", SIZE, DARK)
        fade_start = TITLE_FRAMES - FADE_FRAMES
        for index in range(TITLE_FRAMES):
            frame = card(index / FPS)
            if index >= fade_start:
                fade = ease((index - fade_start + 1) / FADE_FRAMES)
                frame = Image.blend(frame, background, fade)
            frame.save(sequence / f"{index + 1:04d}.png", compress_level=1)
        for index, source in enumerate(body, TITLE_FRAMES + 1):
            (sequence / f"{index:04d}.png").symlink_to(source)
        soundtrack = sequence / "piano.wav"
        write_score(soundtrack)
        subprocess.run([
            "ffmpeg", "-nostdin", "-v", "error", "-y", "-framerate", str(FPS),
            "-i", str(sequence / "%04d.png"), "-i", str(soundtrack),
            "-c:a", "aac", "-b:a", "192k", "-vf", "scale=out_color_matrix=bt709,setsar=1",
            "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
            "-movflags", "+faststart", os.fspath(output),
        ], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("body", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    add_title(args.body.resolve(), args.output)
