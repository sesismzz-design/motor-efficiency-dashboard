"""
Interpolasi numerik - DIIMPLEMENTASIKAN SENDIRI (tanpa scipy.interpolate).

Metode:
  1. Interpolasi linier (piecewise)
  2. Polinom Lagrange (global & lokal/piecewise orde-k)
  3. Spline kubik natural (sistem tridiagonal diselesaikan dengan algoritma Thomas)

Setiap fungsi hanya memakai operasi aritmetika NumPy dasar (penjumlahan,
perkalian, indexing). numpy.searchsorted hanya dipakai untuk mencari indeks
interval, bukan sebagai solver interpolasi.
"""
from __future__ import annotations

import numpy as np


# ---------------------------------------------------------------------------
# Utilitas
# ---------------------------------------------------------------------------
def _cek_input(x, y):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if x.ndim != 1 or x.shape != y.shape:
        raise ValueError("x dan y harus vektor 1-D dengan panjang sama")
    if len(x) < 2:
        raise ValueError("minimal 2 titik data")
    if np.any(np.diff(x) <= 0):
        raise ValueError("x harus naik monoton (strictly increasing)")
    return x, y


def cari_interval(x, xq):
    """Indeks i sehingga x[i] <= xq < x[i+1] (dipotong ke [0, n-2])."""
    i = np.searchsorted(x, xq, side="right") - 1
    return np.clip(i, 0, len(x) - 2)


# ---------------------------------------------------------------------------
# 1. Interpolasi linier
# ---------------------------------------------------------------------------
def linier(x, y, xq):
    """p(xq) = y_i + (y_{i+1}-y_i) * (xq-x_i)/(x_{i+1}-x_i)"""
    x, y = _cek_input(x, y)
    xq = np.asarray(xq, dtype=float)
    i = cari_interval(x, xq)
    h = x[i + 1] - x[i]
    s = (xq - x[i]) / h
    return y[i] + s * (y[i + 1] - y[i])


# ---------------------------------------------------------------------------
# 2. Polinom Lagrange
# ---------------------------------------------------------------------------
def basis_lagrange(xn, xq):
    """Matriks basis L_j(xq) = prod_{m != j} (xq - x_m)/(x_j - x_m).

    Return array berukuran (len(xq), len(xn)).
    """
    xn = np.asarray(xn, dtype=float)
    xq = np.atleast_1d(np.asarray(xq, dtype=float))
    n = len(xn)
    L = np.ones((len(xq), n))
    for j in range(n):
        for m in range(n):
            if m != j:
                L[:, j] *= (xq - xn[m]) / (xn[j] - xn[m])
    return L


def lagrange(x, y, xq):
    """Polinom Lagrange GLOBAL berderajat n-1 melalui semua titik.
    Cocok untuk data sedikit (mis. 5-9 titik uji beban). Untuk data banyak
    akan muncul osilasi Runge -> gunakan lagrange_lokal."""
    x, y = _cek_input(x, y)
    xq_arr = np.asarray(xq, dtype=float)
    L = basis_lagrange(x, xq_arr.ravel())
    return (L @ y).reshape(xq_arr.shape)


def lagrange_lokal(x, y, xq, orde=2):
    """Lagrange piecewise: untuk tiap xq dipakai (orde+1) titik terdekat.
    orde=1 -> linier, orde=2 -> kuadratik, orde=3 -> kubik."""
    x, y = _cek_input(x, y)
    xq_arr = np.atleast_1d(np.asarray(xq, dtype=float))
    n = len(x)
    k = min(orde + 1, n)
    i = cari_interval(x, xq_arr)
    # indeks awal jendela agar xq berada di tengah jendela k titik
    start = np.clip(i - (k - 1) // 2, 0, n - k)
    out = np.zeros_like(xq_arr)
    # vektorisasi: kumpulkan jendela node untuk semua xq
    idx = start[:, None] + np.arange(k)[None, :]          # (nq, k)
    xn = x[idx]
    yn = y[idx]
    for j in range(k):
        Lj = np.ones_like(xq_arr)
        for m in range(k):
            if m != j:
                Lj *= (xq_arr - xn[:, m]) / (xn[:, j] - xn[:, m])
        out += Lj * yn[:, j]
    return out.reshape(np.shape(xq)) if np.ndim(xq) else out[0]


# ---------------------------------------------------------------------------
# 3. Spline kubik natural
# ---------------------------------------------------------------------------
def thomas(a, b, c, d):
    """Menyelesaikan sistem tridiagonal A m = d dengan algoritma Thomas.
    a: sub-diagonal (a[0] tidak dipakai), b: diagonal, c: super-diagonal
    (c[-1] tidak dipakai). Kompleksitas O(n)."""
    n = len(b)
    cp = np.zeros(n)
    dp = np.zeros(n)
    cp[0] = c[0] / b[0]
    dp[0] = d[0] / b[0]
    for i in range(1, n):                       # eliminasi maju
        den = b[i] - a[i] * cp[i - 1]
        cp[i] = c[i] / den if i < n - 1 else 0.0
        dp[i] = (d[i] - a[i] * dp[i - 1]) / den
    m = np.zeros(n)
    m[-1] = dp[-1]
    for i in range(n - 2, -1, -1):              # substitusi mundur
        m[i] = dp[i] - cp[i] * m[i + 1]
    return m


class SplineKubikNatural:
    """S_i(x) = a_i + b_i (x-x_i) + c_i (x-x_i)^2 + d_i (x-x_i)^3

    Syarat: kontinu sampai turunan kedua, dan natural: S''(x_0)=S''(x_n)=0.
    Unknown M_i = S''(x_i) diperoleh dari sistem tridiagonal:
        h_{i-1} M_{i-1} + 2(h_{i-1}+h_i) M_i + h_i M_{i+1}
            = 6[(y_{i+1}-y_i)/h_i - (y_i-y_{i-1})/h_{i-1}]
    """

    def __init__(self, x, y):
        x, y = _cek_input(x, y)
        self.x, self.y = x, y
        n = len(x)
        h = np.diff(x)
        M = np.zeros(n)
        if n > 2:
            a = np.zeros(n - 2)
            b = 2.0 * (h[:-1] + h[1:])
            c = np.zeros(n - 2)
            a[1:] = h[1:-1]
            c[:-1] = h[1:-1]
            d = 6.0 * ((y[2:] - y[1:-1]) / h[1:] - (y[1:-1] - y[:-2]) / h[:-1])
            M[1:-1] = thomas(a, b, c, d)
        self.M = M
        self.h = h
        # koefisien tiap segmen
        self.a = y[:-1]
        self.b = (y[1:] - y[:-1]) / h - h * (2 * M[:-1] + M[1:]) / 6.0
        self.c = M[:-1] / 2.0
        self.d = (M[1:] - M[:-1]) / (6.0 * h)

    def __call__(self, xq):
        xq_arr = np.asarray(xq, dtype=float)
        i = cari_interval(self.x, xq_arr)
        dx = xq_arr - self.x[i]
        return self.a[i] + dx * (self.b[i] + dx * (self.c[i] + dx * self.d[i]))

    def tabel_koefisien(self, maks=None):
        """Tabel koefisien per segmen (untuk penelusuran langkah)."""
        n = len(self.a) if maks is None else min(maks, len(self.a))
        return {
            "segmen": np.arange(n),
            "x_i": self.x[:n],
            "x_i+1": self.x[1:n + 1],
            "a_i": self.a[:n],
            "b_i": self.b[:n],
            "c_i": self.c[:n],
            "d_i": self.d[:n],
            "M_i=S''(x_i)": self.M[:n],
        }


def spline_kubik(x, y, xq):
    return SplineKubikNatural(x, y)(xq)


# ---------------------------------------------------------------------------
# Dispatcher
# ---------------------------------------------------------------------------
METODE = {
    "Linier": lambda x, y, xq: linier(x, y, xq),
    "Lagrange lokal orde 2": lambda x, y, xq: lagrange_lokal(x, y, xq, 2),
    "Lagrange lokal orde 3": lambda x, y, xq: lagrange_lokal(x, y, xq, 3),
    "Spline kubik natural": lambda x, y, xq: spline_kubik(x, y, xq),
}


def interpolasi(metode, x, y, xq):
    if metode == "Lagrange global":
        return lagrange(x, y, xq)
    return METODE[metode](x, y, xq)
