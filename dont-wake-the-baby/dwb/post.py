"""Finishing: grade, restrained bloom, vignette, grain, fades and encoding."""
import os
import subprocess

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, uniform_filter1d

from . import timeline as TL
from .geo import ramp


def _blur(a, s):
    """Cheap wide blur: work at quarter size with a separable Gaussian."""
    h, w = a.shape[:2]
    k = 4
    im = a[:h - h % k, :w - w % k].reshape(h // k, k, w // k, k, 3).mean((1, 3))
    im = np.stack([gaussian_filter(im[..., i], s / k, mode='nearest') for i in range(3)], -1).astype(np.float32)
    out = np.stack([np.asarray(Image.fromarray(im[..., i]).resize((w, h), Image.BILINEAR)) for i in range(3)], -1)
    return out


# per-shot trims: exposure, contrast, saturation, warmth
TRIM = {
    '16': (1.0, 1.00, 1.04, -.015), '17': (1.02, 1.04, 1.0, -.01), '15': (1.04, 1.04, 1.06, 0.), '18': (1.0, 1.03, 1.02, 0.),
    '23': (1.0, 1.05, 1.0, 0.), '24': (1.04, 1.04, 1.05, .01), '26': (1.03, .98, 1.0, .03), '27': (1.03, 1.0, 1.02, .03), '28': (1.03, 1.0, 1.04, .03)}


def grade(rgb, f):
    """Grade one display-referred frame (H, W, 3 floats in 0..1)."""
    s = TL.shot_at(f)
    ex, co, sa, wa = TRIM.get(s.name[:2], (1., 1., 1., 0.))
    x = rgb.astype(np.float32) * 1.05 * ex
    h, w = x.shape[:2]
    # bloom only from true highlights, wide and faint
    lum = x @ np.array([.2126, .7152, .0722], np.float32)
    hot = x * np.clip((lum - .78) / .30, 0, 1)[..., None]
    b = _blur(hot, w * .010) * .55 + _blur(hot, w * .035) * .45
    x = x + b * .20 * np.array([1.05, .96, .84], np.float32)
    # split tone: golden lights, plum shadows
    lum = np.clip(x @ np.array([.2126, .7152, .0722], np.float32), 0, 1)[..., None]
    x = x * (1 + (lum ** 1.1) * np.array([.050 + wa, .012, -.060 - wa], np.float32)) + (1 - lum) ** 3 * np.array([.010, .001, .014], np.float32)
    # filmic contrast around middle grey
    p = .42
    c = 1.13 * co
    x = np.clip(x, 0, 1.4)
    x = np.where(x < p, p * (x / p) ** c, 1 - (1 - p) * np.clip((1.0 - np.minimum(x, 1.)) / (1 - p), 0, 1) ** c)
    # vibrance: lift muted colours more than vivid ones
    g = (x @ np.array([.2126, .7152, .0722], np.float32))[..., None]
    sat = x.max(-1, keepdims=True) - x.min(-1, keepdims=True)
    x = g + (x - g) * (1 + (.26 * sa - .16 * sat))
    # vignette and grain
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r2 = ((xx / w - .5) ** 2 * 1.15 + (yy / h - .5) ** 2) * 2
    x = x * (1 - .30 * np.clip(r2, 0, 1) ** 1.5)[..., None]
    rng = np.random.default_rng(f)
    n = rng.normal(0, 1, (h // 2 + 1, w // 2 + 1)).astype(np.float32)
    n = np.repeat(np.repeat(n, 2, 0), 2, 1)[:h, :w] * .45 + rng.normal(0, .8, (h, w)).astype(np.float32)
    x = x + (n * .0065 * (1.1 - lum[..., 0]))[..., None]
    # a breath of black at the head of the film
    if f < 10:
        x = x * float(ramp(f, -1, 10))
    return np.clip(x, 0, 1)


def frame(src, f, size=(1920, 1080)):
    """Load a rendered frame, conform it to size and grade it. Returns uint8 RGB."""
    if f >= TL.BY['29'].f0:
        return np.zeros((size[1], size[0], 3), np.uint8)
    im = Image.open(src).convert('RGB')
    if im.size != size:
        im = im.resize(size, Image.LANCZOS)
        a = np.asarray(im, np.float32) / 255
        soft = np.stack([gaussian_filter(a[..., i], 1.0) for i in range(3)], -1)
        a = np.clip(a + (a - soft) * .45, 0, 1)
    else:
        a = np.asarray(im, np.float32) / 255
    return (grade(a, f) * 255 + .5).astype(np.uint8)
