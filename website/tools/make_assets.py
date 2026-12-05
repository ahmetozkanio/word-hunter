"""Build web-sized images from the WordHunter app repository.

Usage: python3 website/tools/make_assets.py ~/Desktop/MyProjects/WordHunter
Writes WebP screens, icons and the social card into website/public/assets/.
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "public" / "assets"
# App Store screenshot folder -> file suffix used by the pages ("img" in src/<lang>.json).
LOCALES = [("en-US", "en"), ("tr", "tr"), ("de", "de"), ("es", "es"), ("fr", "fr"), ("pt-BR", "pt-br"),
           ("ru", "ru"), ("ja", "ja"), ("zh-Hans", "zh-hans"), ("ar", "ar"), ("hi", "hi")]
SCREENS = ["01-Safari", "02-Widgets", "03-Word-Cards", "04-Share",
           "05-Spaced-Repetition", "06-Word-Library", "07-Study", "08-Daily-Goal"]
# The store art has a headline and a backdrop around the phone; keep only the device
# (and the Safari badge on the first screen) on a transparent background.
PHONE = (120, 481, 1199, 2762)      # frame bounds in the 1320 x 2868 store art
PHONE_RADIUS = 168
SAFARI_BADGE = (28, 594, 292, 840)  # only on 01-Safari
SCALE = 640 / (PHONE[2] - PHONE[0])
SS = 3                              # supersampling for smooth mask edges


def device_mask(size, offset_x, badge):
    w, h = size
    mask = Image.new("L", (w * SS, h * SS), 0)
    draw = ImageDraw.Draw(mask)
    x0 = offset_x
    draw.rounded_rectangle([x0 * SS, 0, (x0 + PHONE[2] - PHONE[0]) * SS - 1, h * SS - 1], PHONE_RADIUS * SS, fill=255)
    if badge:
        bx0, by0, bx1, by1 = badge
        left = PHONE[0] - offset_x
        draw.rounded_rectangle([(bx0 - left) * SS, (by0 - PHONE[1]) * SS, (bx1 - left) * SS, (by1 - PHONE[1]) * SS], 58 * SS, fill=255)
    return mask.resize(size, Image.LANCZOS)


def main(repo):
    repo = Path(repo).expanduser()
    OUT.mkdir(parents=True, exist_ok=True)
    for locale, suffix in LOCALES:
        for name in SCREENS:
            image = Image.open(repo / "AppStore/screenshots/1.1.0" / locale / f"{name}.jpg").convert("RGB")
            badge = SAFARI_BADGE if name == "01-Safari" else None
            left = badge[0] if badge else PHONE[0]
            image = image.crop((left, PHONE[1], PHONE[2], PHONE[3])).convert("RGBA")
            image.putalpha(device_mask(image.size, PHONE[0] - left, badge))
            size = (round(image.width * SCALE), round(image.height * SCALE))
            image.resize(size, Image.LANCZOS).save(
                OUT / f"{name.lower()}-{suffix}.webp", "WEBP", quality=84, method=6)

    icon = Image.open(repo / "WordHunter/Resources/Assets.xcassets/AppIcon.appiconset/Light 1.png").convert("RGBA")
    icon.resize((180, 180), Image.LANCZOS).save(OUT / "apple-touch-icon.png")
    icon.resize((64, 64), Image.LANCZOS).save(OUT / "favicon.png")
    icon.resize((256, 256), Image.LANCZOS).save(OUT / "app-icon.png")

    header = Image.open(repo / "AppStore/creative-header/wordhunter-product-page-header.png").convert("RGB")
    scale = 630 / header.height
    header = header.resize((round(header.width * scale), 630), Image.LANCZOS)
    left = (header.width - 1200) // 2
    header.crop((left, 0, left + 1200, 630)).save(OUT / "social-card.jpg", quality=85, optimize=True)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "~/Desktop/MyProjects/WordHunter")
