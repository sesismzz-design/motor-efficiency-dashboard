"""Uji otomatis: bandingkan implementasi sendiri dengan pustaka referensi.
Jalankan:  python -m pytest -q   (dari folder dashboard)"""
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from numerik import integrasi as itg  # noqa: E402
from numerik import interpolasi as ip  # noqa: E402

trapz_ref = getattr(np, "trapezoid", None) or np.trapz


def test_trapesium_sama_dengan_numpy():
    x = np.sort(np.random.default_rng(0).uniform(0, 5, 200))
    y = np.sin(x) * x
    assert itg.trapesium(x, y) == pytest.approx(trapz_ref(y, x), rel=1e-12)


def test_simpson_eksak_untuk_kubik():
    x = np.linspace(0, 2, 11)          # 10 interval (genap)
    assert itg.simpson13(x, x**3) == pytest.approx(4.0, abs=1e-12)
    x = np.linspace(0, 2, 12)          # 11 interval (ganjil -> 1/3 + 3/8)
    assert itg.simpson13(x, x**3) == pytest.approx(4.0, abs=1e-12)


def test_orde_konvergensi():
    e = [abs(itg.integrasi_fungsi(np.sin, 0, np.pi, n, "Trapesium") - 2) for n in (16, 32)]
    assert 3.9 < e[0] / e[1] < 4.1     # orde 2
    e = [abs(itg.integrasi_fungsi(np.sin, 0, np.pi, n, "Simpson 1/3") - 2) for n in (16, 32)]
    assert 15 < e[0] / e[1] < 17       # orde 4


def test_linier_sama_dengan_numpy_interp():
    x = np.linspace(0, 1, 9)
    y = x**2
    xq = np.linspace(0, 1, 50)
    assert np.allclose(ip.linier(x, y, xq), np.interp(xq, x, y))


def test_lagrange_eksak_polinom():
    x = np.array([0.0, 1.0, 2.5, 4.0])
    y = 2 * x**3 - x + 1
    xq = np.linspace(0, 4, 30)
    assert np.allclose(ip.lagrange(x, y, xq), 2 * xq**3 - xq + 1)
    assert np.allclose(ip.lagrange_lokal(x, y, xq, 3), 2 * xq**3 - xq + 1)


def test_spline_melalui_titik_dan_natural():
    x = np.array([0, 0.5, 1.3, 2.0, 3.1, 4.0])
    y = np.cos(x)
    s = ip.SplineKubikNatural(x, y)
    assert np.allclose(s(x), y)
    assert s.M[0] == 0 and s.M[-1] == 0


def test_spline_vs_scipy_jika_ada():
    sp = pytest.importorskip("scipy.interpolate")
    x = np.linspace(0, 10, 15)
    y = np.sin(x)
    xq = np.linspace(0, 10, 200)
    ref = sp.CubicSpline(x, y, bc_type="natural")(xq)
    assert np.allclose(ip.spline_kubik(x, y, xq), ref, atol=1e-12)


def test_thomas():
    rng = np.random.default_rng(1)
    n = 8
    b = 4 + rng.random(n)
    a = np.r_[0, rng.random(n - 1)]
    c = np.r_[rng.random(n - 1), 0]
    A = np.diag(b) + np.diag(a[1:], -1) + np.diag(c[:-1], 1)
    d = rng.random(n)
    assert np.allclose(ip.thomas(a, b, c, d), np.linalg.solve(A, d))
