#!/usr/bin/env python3
"""Check the WCAG contrast ratio of two colors.

Usage:
    contrast.py <fg> <bg> [--large | --ui] [--suggest]

Colors: #rgb, #rgba, #rrggbb, #rrggbbaa, rgb(), rgba() and basic CSS names.
Exit codes: 0 = passes AA, 1 = fails AA, 2 = usage error.
"""

import argparse
import colorsys
import math
import re
import sys

NAMED = {
    "black": "#000000", "silver": "#c0c0c0", "gray": "#808080", "grey": "#808080",
    "white": "#ffffff", "maroon": "#800000", "red": "#ff0000", "purple": "#800080",
    "fuchsia": "#ff00ff", "magenta": "#ff00ff", "green": "#008000", "lime": "#00ff00",
    "olive": "#808000", "yellow": "#ffff00", "navy": "#000080", "blue": "#0000ff",
    "teal": "#008080", "aqua": "#00ffff", "cyan": "#00ffff", "orange": "#ffa500",
    "pink": "#ffc0cb", "brown": "#a52a2a", "gold": "#ffd700", "indigo": "#4b0082",
    "violet": "#ee82ee", "crimson": "#dc143c", "tomato": "#ff6347", "coral": "#ff7f50",
    "salmon": "#fa8072", "darkgray": "#a9a9a9", "darkgrey": "#a9a9a9",
    "lightgray": "#d3d3d3", "lightgrey": "#d3d3d3", "dimgray": "#696969",
    "dimgrey": "#696969", "whitesmoke": "#f5f5f5", "darkblue": "#00008b",
    "darkgreen": "#006400", "darkred": "#8b0000", "transparent": "#00000000",
}


def parse_color(text):
    """Return (r, g, b, alpha): channels 0-255, alpha 0-1."""
    value = NAMED.get(text.strip().lower(), text.strip().lower())
    match = re.fullmatch(r"#([0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})", value)
    if match:
        digits = match.group(1)
        if len(digits) <= 4:
            digits = "".join(d * 2 for d in digits)
        parts = [int(digits[i:i + 2], 16) for i in range(0, len(digits), 2)]
        return (*parts[:3], parts[3] / 255 if len(parts) == 4 else 1.0)

    match = re.fullmatch(r"rgba?\(([^()]*)\)", value)
    parts = [p for p in re.split(r"[\s,/]+", match.group(1).strip()) if p] if match else []
    if len(parts) in (3, 4):
        try:
            channels = [float(p[:-1]) * 2.55 if p.endswith("%") else float(p) for p in parts[:3]]
            alpha = 1.0
            if len(parts) == 4:
                alpha = float(parts[3][:-1]) / 100 if parts[3].endswith("%") else float(parts[3])
            if all(map(math.isfinite, channels + [alpha])):
                return (*(min(255.0, max(0.0, c)) for c in channels), min(1.0, max(0.0, alpha)))
        except ValueError:
            pass
    raise argparse.ArgumentTypeError(f"not a supported color: {text!r}")


def composite(top, bottom):
    """Place a color with alpha over an opaque one."""
    alpha = top[3]
    return tuple(top[i] * alpha + bottom[i] * (1 - alpha) for i in range(3))


def luminance(rgb):
    """WCAG relative luminance."""
    def linear(channel):
        c = channel / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = map(linear, rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def to_hex(rgb):
    return "#" + "".join(f"{round(c):02x}" for c in rgb)


def shown(ratio):
    """Round down, so that 4.499 is never shown as a passing 4.50."""
    return f"{math.floor(ratio * 100) / 100:.2f}:1"


def suggest(fg, bg, target):
    """Nearest passing color with the same hue, changing only HLS lightness."""
    hue, light, saturation = colorsys.rgb_to_hls(*(c / 255 for c in fg))
    darken = contrast((0, 0, 0), bg) >= contrast((255, 255, 255), bg)
    steps = 1000
    for step in range(1, steps + 1):
        level = light * (1 - step / steps) if darken else light + (1 - light) * step / steps
        rgb = tuple(round(c * 255) for c in colorsys.hls_to_rgb(hue, level, saturation))
        if contrast(rgb, bg) >= target:
            return rgb
    return None


def main():
    parser = argparse.ArgumentParser(description="Check WCAG color contrast.")
    parser.add_argument("fg", type=parse_color, help="text or icon color")
    parser.add_argument("bg", type=parse_color, help="background color")
    size = parser.add_mutually_exclusive_group()
    size.add_argument("--large", action="store_true", help="text of 24px+, or 18.66px+ bold")
    size.add_argument("--ui", action="store_true", help="UI components and graphics (1.4.11)")
    parser.add_argument("--suggest", action="store_true", help="suggest a passing foreground")
    args = parser.parse_args()

    bg = composite(args.bg, (255, 255, 255))
    fg = composite(args.fg, bg)
    ratio = contrast(fg, bg)

    if args.ui:
        kind, aa, aaa = "UI component", 3.0, None
    elif args.large:
        kind, aa, aaa = "large text", 3.0, 4.5
    else:
        kind, aa, aaa = "normal text", 4.5, 7.0

    passed = ratio >= aa
    print(f"Foreground {to_hex(fg)} on background {to_hex(bg)}")
    if args.bg[3] < 1:
        print("Note: the background is transparent, so it was placed over white.")
    if args.fg[3] < 1:
        print("Note: the foreground is transparent, so it was placed over the background.")
    print(f"Contrast {shown(ratio)}")
    print(f"{'PASS' if passed else 'FAIL'} AA  ({kind}, needs {aa:g}:1)")
    if aaa:
        print(f"{'PASS' if ratio >= aaa else 'FAIL'} AAA ({kind}, needs {aaa:g}:1)")

    if args.suggest:
        if passed:
            print("Suggestion: no change needed")
        else:
            color = suggest(fg, bg, aa)
            if color:
                print(f"Suggestion: {to_hex(color)} ({shown(contrast(color, bg))}, passes AA)")
            else:
                print("Suggestion: no color with this hue passes on this background")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
