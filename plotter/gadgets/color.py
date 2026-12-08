"""Colors: conversions, gradients from color stops, and stored palettes.

Two palette kinds, stored as YAML in palettes/<name>.yaml:

    kind: discrete                    kind: continuous
    colors: ["#1f77b4", ...]          mode: oklab          # rgb | hsv_short | hsv_long | oklab
                                      stops: [[0, "#2c105c"], [0.5, "#d1495b"], [1, "#f6e27f"]]

A discrete palette is a list of distinct colors (traces, categories).  A
continuous palette is a recipe (stops + interpolation mode) that can be sampled
at any resolution (colormaps, or N colors for an ordered series).

Colors may be given as hex ("#1f77b4"), 0-1 RGB, 0-255 RGB, or matplotlib names.

Command line:  python -m plotter.gadgets.color <name> [...]   -> swatch PNG + lightness check
               python -m plotter.gadgets.color import <file.pal> [...]  -> palettes/<stem>.yaml
"""
import sys
import warnings
from pathlib import Path

import matplotlib.colors as mcolors
import numpy as np
import yaml

PALETTES_DIR = Path(__file__).resolve().parents[2] / "palettes"
MODES = ("rgb", "hsv_short", "hsv_long", "oklab", "oklch_short", "oklch_long")


# ---------------------------------------------------------------- conversions
def to_rgb(c):
    """Any color spec -> float RGB in [0, 1].  A 3-sequence with any value > 1
    is read as 0-255."""
    if isinstance(c, str):
        return np.array(mcolors.to_rgb(c))
    c = np.asarray(c, dtype=float)[:3]
    return c / 255 if c.max() > 1 else c


def to_hex(rgb):
    return mcolors.to_hex(np.clip(rgb, 0, 1))


def to_255(rgb):
    return tuple(int(round(v * 255)) for v in np.clip(rgb, 0, 1))


def rgb_to_hsv(rgb):
    """RGB (0-1) -> HSV/HSB with h, s, v all in [0, 1]. Works on (..., 3) arrays."""
    return mcolors.rgb_to_hsv(np.asarray(rgb, dtype=float))


def hsv_to_rgb(hsv):
    return mcolors.hsv_to_rgb(np.asarray(hsv, dtype=float))


def _lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _gamma(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


_M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                [0.2119034982, 0.6806995451, 0.1073969566],
                [0.0883024619, 0.2817188376, 0.6299787005]])
_M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                [1.9779984951, -2.4285922050, 0.4505937099],
                [0.0259040371, 0.7827717662, -0.8086757660]])


def rgb_to_oklab(rgb):
    """sRGB (0-1) -> OKLab (L, a, b); L is perceived lightness in [0, 1]."""
    lms = _lin(np.asarray(rgb, dtype=float)) @ _M1.T
    return np.cbrt(lms) @ _M2.T


def oklab_to_rgb(lab):
    lms = (np.asarray(lab, dtype=float) @ np.linalg.inv(_M2).T) ** 3
    return _gamma(lms @ np.linalg.inv(_M1).T)


# ------------------------------------------------------------------ gradients
def check_stops(stops):
    """stops: [[pos, color], ...] -> (positions, (k,3) RGB). Requires 0 and 1."""
    pos = np.array([float(p) for p, _ in stops])
    if len(pos) < 2 or pos[0] != 0 or pos[-1] != 1:
        raise ValueError("stops must start at 0 and end at 1")
    if np.any(np.diff(pos) <= 0):
        raise ValueError(f"stop positions must be strictly increasing: {pos.tolist()}")
    return pos, np.array([to_rgb(c) for _, c in stops])


def gradient(stops, n=256, mode="oklab"):
    """Sample n colors (n x 3 RGB) between color stops.

    rgb        straight line in RGB
    hsv_short  hue takes the short way round the color wheel, S and V linear
    hsv_long   hue takes the long way round, S and V linear
    oklab      straight line in OKLab (perceptually even steps; default)
    oklch_short / oklch_long
               perceptual version of hsv_short / hsv_long: hue arcs round the
               OKLab wheel while lightness and chroma change linearly
    """
    pos, rgb = check_stops(stops)
    t = np.linspace(0, 1, n)
    if mode == "rgb":
        space = rgb
    elif mode == "oklab":
        space = rgb_to_oklab(rgb)
    elif mode in ("hsv_short", "hsv_long", "oklch_short", "oklch_long"):
        if mode.startswith("hsv"):
            space = rgb_to_hsv(rgb)
        else:                                 # OKLCh: (hue/2pi, chroma, L) to reuse the hue code
            lab = rgb_to_oklab(rgb)
            space = np.column_stack([np.arctan2(lab[:, 2], lab[:, 1]) / (2 * np.pi) % 1,
                                     np.hypot(lab[:, 1], lab[:, 2]), lab[:, 0]])
        h = space[:, 0].copy()
        for i in range(1, len(h)):            # unwrap hue segment by segment
            d = h[i] - h[i - 1]
            d = (d + 0.5) % 1 - 0.5           # short way, in (-0.5, 0.5]
            if mode.endswith("_long") and d != 0:
                d -= np.sign(d)               # go the other way round
            h[i] = h[i - 1] + d
        space = np.column_stack([h, space[:, 1:]])
    else:
        raise ValueError(f"mode must be one of {MODES}")
    out = np.column_stack([np.interp(t, pos, space[:, k]) for k in range(3)])
    if mode == "oklab":
        return oklab_to_rgb(out)
    if mode.startswith("hsv"):
        out[:, 0] %= 1
        return hsv_to_rgb(out)
    if mode.startswith("oklch"):
        ang = out[:, 0] * 2 * np.pi
        return np.clip(oklab_to_rgb(np.column_stack([out[:, 2], out[:, 1] * np.cos(ang),
                                                     out[:, 1] * np.sin(ang)])), 0, 1)
    return out


# ------------------------------------------------------------------- palettes
class DiscretePalette:
    kind = "discrete"

    def __init__(self, colors, name=""):
        self.name = name
        self.rgb = np.array([to_rgb(c) for c in colors])

    def __len__(self):
        return len(self.rgb)

    def colors(self, n=None):
        """First n colors (cycling if n > len), as RGB rows."""
        n = len(self) if n is None else n
        return self.rgb[np.arange(n) % len(self)]

    def reversed(self):
        return DiscretePalette(self.rgb[::-1], self.name + "_r")

    def cmap(self):
        return mcolors.ListedColormap(self.rgb, name=self.name)

    def to_dict(self):
        return {"kind": self.kind, "colors": [to_hex(c) for c in self.rgb]}


class ContinuousPalette:
    kind = "continuous"

    def __init__(self, stops, mode="oklab", name=""):
        check_stops(stops)
        self.name, self.mode = name, mode
        self.stops = [[float(p), to_hex(to_rgb(c))] for p, c in stops]

    def colors(self, n=256):
        """n evenly spaced samples (n=5 -> both ends + 3 between), as RGB rows."""
        return gradient(self.stops, n, self.mode)

    def reversed(self):
        return ContinuousPalette([[1 - p, c] for p, c in self.stops[::-1]],
                                 self.mode, self.name + "_r")

    def cmap(self, n=256):
        return mcolors.ListedColormap(self.colors(n), name=self.name)

    def to_dict(self):
        return {"kind": self.kind, "mode": self.mode, "stops": self.stops}


def change_brightness(palette, amount, space="oklab"):
    """Return a lighter (amount > 0) or darker (amount < 0) copy of a palette.

    amount is a shift on a 0-1 brightness scale, e.g. +0.1 = 10 % lighter.
    space: 'oklab' shifts perceived lightness L (hue kept, colors look equally
           shifted); 'hsv' shifts HSB brightness V (simpler, less even:
           yellows and blues change by visibly different amounts).
    Results are clipped to the displayable range, so colors already at
    black/white cannot move further.  Continuous palettes shift their stops.
    """
    def shift(rgb):
        rgb = np.atleast_2d(rgb)
        if space == "oklab":
            lab = rgb_to_oklab(rgb)
            lab[:, 0] = np.clip(lab[:, 0] + amount, 0, 1)
            return np.clip(oklab_to_rgb(lab), 0, 1)
        if space == "hsv":
            hsv = rgb_to_hsv(rgb)
            hsv[:, 2] = np.clip(hsv[:, 2] + amount, 0, 1)
            return hsv_to_rgb(hsv)
        raise ValueError("space must be 'oklab' or 'hsv'")

    tag = f"{palette.name}_{'+' if amount >= 0 else ''}{amount:g}"
    if palette.kind == "discrete":
        return DiscretePalette(shift(palette.rgb), tag)
    new = shift(np.array([to_rgb(c) for _, c in palette.stops]))
    return ContinuousPalette([[p, c] for (p, _), c in zip(palette.stops, new)], palette.mode, tag)


def read_pal(path):
    """Read a Microsoft RIFF palette (.pal, as written by OriginLab) -> (n, 3) RGB 0-1.

    Layout: 'RIFF' size 'PAL ' 'data' size, then a LOGPALETTE: version (u16),
    count (u16), and count x (R, G, B, flags) bytes.  Flags are ignored.
    """
    import struct
    b = Path(path).read_bytes()
    if b[:4] != b"RIFF" or b[8:12] != b"PAL " or b[12:16] != b"data":
        raise ValueError(f"{path} is not a RIFF PAL file")
    n = struct.unpack("<H", b[22:24])[0]
    raw = np.frombuffer(b[24:24 + 4 * n], dtype=np.uint8).reshape(n, 4)
    return raw[:, :3] / 255


def import_pal(path, name=None, kind=None, save_it=True):
    """Convert an Origin .pal into a palette (and save palettes/<name>.yaml).

    kind: 'discrete' or 'continuous'; default: continuous when the file holds
    more than 32 colors (Origin colormaps are 256), else discrete (color lists).
    Continuous palettes keep every entry as an evenly spaced stop (mode rgb),
    which reproduces the Origin map exactly.
    """
    rgb = read_pal(path)
    name = name or Path(path).stem
    kind = kind or ("continuous" if len(rgb) > 32 else "discrete")
    if kind == "discrete":
        pal = DiscretePalette(rgb, name)
    else:
        pal = ContinuousPalette([[p, c] for p, c in zip(np.linspace(0, 1, len(rgb)), rgb)],
                                "rgb", name)
    if save_it:
        save(pal, name)
    return pal


def save(palette, name=None):
    name = name or palette.name
    PALETTES_DIR.mkdir(exist_ok=True)
    p = PALETTES_DIR / f"{name}.yaml"
    p.write_text(yaml.safe_dump(palette.to_dict(), sort_keys=False), encoding="utf-8")
    return p


def load(name):
    """Palette by name (palettes/<name>.yaml), path, or matplotlib colormap name
    ('tab10', 'viridis', ...). Local palettes win over matplotlib names.
    A '_r' suffix reverses it."""
    if not Path(name).suffix and not (PALETTES_DIR / f"{name.removesuffix('_r')}.yaml").exists():
        return _from_matplotlib(name)
    rev = name.endswith("_r") and not (PALETTES_DIR / f"{name}.yaml").exists()
    base = name[:-2] if rev else name
    p = Path(base) if Path(base).suffix else PALETTES_DIR / f"{base}.yaml"
    with open(p, encoding="utf-8") as f:
        d = yaml.safe_load(f)
    pal = (DiscretePalette(d["colors"], p.stem) if d["kind"] == "discrete"
           else ContinuousPalette(d["stops"], d.get("mode", "oklab"), p.stem))
    return pal.reversed() if rev else pal


def _from_matplotlib(name):
    """Wrap a matplotlib colormap: qualitative ones (ListedColormap with <= 20
    colors, e.g. tab10, Set1) become discrete, the rest continuous."""
    import matplotlib
    if name not in matplotlib.colormaps:
        raise FileNotFoundError(f"no palette {name!r} in {PALETTES_DIR} or matplotlib")
    cm = matplotlib.colormaps[name]
    if isinstance(cm, mcolors.ListedColormap) and cm.N <= 20:
        return DiscretePalette(cm.colors, name)
    t = np.linspace(0, 1, 256)          # dense stops reproduce the map exactly
    return ContinuousPalette([[p, c] for p, c in zip(t, cm(t)[:, :3])], "rgb", name)


def get_cmap(name):
    """A stored or matplotlib palette as a matplotlib colormap."""
    import matplotlib
    if name in matplotlib.colormaps and not (PALETTES_DIR / f"{name}.yaml").exists():
        return matplotlib.colormaps[name]
    return load(name).cmap()


def trace_colors(spec, n):
    """n colors for n traces.  spec: a palette name, or {name, range: [lo, hi]}.
    Discrete palettes cycle; continuous ones are sampled evenly over `range`
    (default [0, 1]; e.g. [0.1, 0.85] to skip a too-pale end)."""
    if isinstance(spec, dict):
        pal, (lo, hi) = load(spec["name"]), spec.get("range", (0, 1))
    else:
        pal, lo, hi = load(spec), 0, 1
    if pal.kind == "discrete":
        return pal.colors(n)
    full = pal.colors(1001)
    t = np.linspace(lo, hi, n) if n > 1 else np.array([(lo + hi) / 2])
    return full[np.round(t * 1000).astype(int)]


# -------------------------------------------------------------------- checks
def lightness(rgb):
    return rgb_to_oklab(rgb)[..., 0]


def check_lightness(palette, n=64):
    """For continuous palettes: warn if perceived lightness is not monotonic
    (reads poorly in grayscale / for color-blind readers). Returns L samples."""
    L = lightness(palette.colors(n))
    if palette.kind == "continuous":
        d = np.diff(L)
        if not (np.all(d >= -1e-3) or np.all(d <= 1e-3)):
            warnings.warn(f"palette {palette.name!r}: lightness is not monotonic "
                          f"(L from {L.min():.2f} to {L.max():.2f})")
    return L


def swatch(palette, path=None, n=None):
    """Save a PNG strip of the palette with its lightness curve underneath."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rgb = palette.colors(n or (len(palette) if palette.kind == "discrete" else 256))
    fig, (a, b) = plt.subplots(2, 1, figsize=(4, 1.4), height_ratios=[2, 1],
                               layout="constrained")
    a.imshow(rgb[None], aspect="auto", extent=(0, 1, 0, 1))
    a.set_axis_off()
    a.set_title(f"{palette.name} ({palette.kind}"
                + (f", {palette.mode})" if palette.kind == "continuous" else ")"), fontsize=7)
    b.plot(np.linspace(0, 1, len(rgb)), lightness(rgb), "k.-" if len(rgb) < 30 else "k-", lw=0.8)
    b.set_ylim(0, 1)
    b.set_ylabel("L", fontsize=6)
    b.tick_params(labelsize=6)
    path = Path(path or f"output/palettes/{palette.name}.png")
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path


if __name__ == "__main__":
    if sys.argv[1:2] == ["import"]:
        for f in sys.argv[2:]:
            pal = import_pal(f)
            print(f"imported {f} -> palettes/{pal.name}.yaml ({pal.kind})")
        sys.exit()
    for name in sys.argv[1:]:
        pal = load(name)
        check_lightness(pal)
        print("saved", swatch(pal))
