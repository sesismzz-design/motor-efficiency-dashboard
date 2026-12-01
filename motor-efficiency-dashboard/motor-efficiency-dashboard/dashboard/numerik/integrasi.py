"""
Integrasi numerik - DIIMPLEMENTASIKAN SENDIRI (tanpa numpy.trapz / scipy).

Metode:
  1. Trapesium komposit (boleh grid tidak seragam)
  2. Simpson 1/3 komposit (grid seragam; bila jumlah interval ganjil, 3
     interval terakhir memakai Simpson 3/8 sehingga orde tetap 4)
  3. Simpson 3/8 komposit
  4. Trapesium kumulatif (untuk kurva energi E(t))

Dipakai untuk energi:  E = integral P(t) dt
"""
from __future__ import annotations

import numpy as np


def _cek(x, y):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if x.shape != y.shape or x.ndim != 1:
        raise ValueError("x dan y harus vektor 1-D berukuran sama")
    if len(x) < 2:
        raise ValueError("minimal 2 titik")
    return x, y


def seragam(x, rtol=1e-6):
    h = np.diff(np.asarray(x, dtype=float))
    return bool(np.all(np.abs(h - h.mean()) <= rtol * abs(h.mean())))


# ---------------------------------------------------------------------------
def trapesium(x, y, jejak=False):
    """I = sum_i (x_{i+1}-x_i) * (y_i + y_{i+1}) / 2     galat O(h^2)"""
    x, y = _cek(x, y)
    h = x[1:] - x[:-1]
    kontribusi = h * (y[:-1] + y[1:]) / 2.0
    total = 0.0
    for v in kontribusi:            # penjumlahan eksplisit (dapat ditelusuri)
        total += v
    if jejak:
        return total, {"x_i": x[:-1], "x_i+1": x[1:], "h": h,
                       "y_i": y[:-1], "y_i+1": y[1:], "luas_segmen": kontribusi}
    return total


def trapesium_kumulatif(x, y):
    """E(t_k) = integral_0^{t_k} y dt   (E(t_0) = 0)"""
    x, y = _cek(x, y)
    seg = (x[1:] - x[:-1]) * (y[:-1] + y[1:]) / 2.0
    out = np.zeros_like(x)
    acc = 0.0
    for k, v in enumerate(seg, start=1):
        acc += v
        out[k] = acc
    return out


def simpson38(x, y, jejak=False):
    """Simpson 3/8 komposit: jumlah interval kelipatan 3, grid seragam.
    Per 3 interval: 3h/8 (y0 + 3y1 + 3y2 + y3)"""
    x, y = _cek(x, y)
    n = len(x) - 1
    if n % 3 != 0:
        raise ValueError("Simpson 3/8 butuh jumlah interval kelipatan 3")
    if not seragam(x):
        raise ValueError("Simpson 3/8 butuh grid seragam")
    h = (x[-1] - x[0]) / n
    total, seg = 0.0, []
    for i in range(0, n, 3):
        v = 3 * h / 8 * (y[i] + 3 * y[i + 1] + 3 * y[i + 2] + y[i + 3])
        seg.append((x[i], x[i + 3], "3/8", v))
        total += v
    return (total, seg) if jejak else total


def simpson13(x, y, jejak=False):
    """Simpson 1/3 komposit, galat O(h^4):
        I = h/3 [y0 + 4(y1+y3+...) + 2(y2+y4+...) + yn]
    Jika jumlah interval n ganjil: n-3 interval pertama pakai 1/3, 3 interval
    terakhir pakai 3/8. Jika n == 1: fallback trapesium."""
    x, y = _cek(x, y)
    if not seragam(x):
        raise ValueError("Simpson butuh grid seragam -> lakukan resampling "
                         "dengan interpolasi terlebih dahulu")
    n = len(x) - 1
    h = (x[-1] - x[0]) / n
    seg = []
    if n == 1:
        v = trapesium(x, y)
        return (v, [(x[0], x[1], "trap", v)]) if jejak else v
    if n == 3:
        return simpson38(x, y, jejak)
    n13 = n if n % 2 == 0 else n - 3
    total = 0.0
    for i in range(0, n13, 2):
        v = h / 3 * (y[i] + 4 * y[i + 1] + y[i + 2])
        seg.append((x[i], x[i + 2], "1/3", v))
        total += v
    if n13 < n:  # sisa 3 interval -> Simpson 3/8
        i = n13
        v = 3 * h / 8 * (y[i] + 3 * y[i + 1] + 3 * y[i + 2] + y[i + 3])
        seg.append((x[i], x[i + 3], "3/8", v))
        total += v
    return (total, seg) if jejak else total


METODE = {
    "Trapesium": trapesium,
    "Simpson 1/3": simpson13,
}


def integrasi(metode, x, y):
    return METODE[metode](x, y)


def integrasi_fungsi(f, a, b, n, metode="Trapesium"):
    """Integrasi fungsi analitik f pada [a,b] dengan n interval (uji validasi)."""
    x = a + (b - a) * np.arange(n + 1) / n
    return METODE[metode](x, f(x))
