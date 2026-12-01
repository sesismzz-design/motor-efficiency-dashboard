"""
Validasi & evaluasi error:
  - konvergensi integrasi terhadap ukuran langkah h (orde empiris)
  - uji integrasi pada fungsi analitik
  - hold-out interpolasi (residual)
  - leave-one-out pada titik kurva efisiensi
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import integrasi as itg
from . import interpolasi as ip


def konvergensi_data(t, y, ref, faktor=None):
    """Data didesimasi (ambil tiap k sampel) -> integrasi -> error vs ref.
    Faktor dipilih dari pembagi jumlah interval agar titik akhir tetap ikut."""
    t = np.asarray(t, float)
    y = np.asarray(y, float)
    if faktor is None:
        n = len(t) - 1
        faktor = [k for k in range(1, n // 6 + 1) if n % k == 0][:12]
    baris = []
    for k in faktor:
        ts, ys = t[::k], y[::k]
        if (len(ts) - 1) < 3:
            continue
        # pastikan titik akhir sama agar domain integrasi identik
        if ts[-1] != t[-1]:
            continue
        h = ts[1] - ts[0]
        for m in ("Trapesium", "Simpson 1/3"):
            val = itg.integrasi(m, ts, ys)
            baris.append({"faktor": k, "h_s": h, "metode": m, "nilai": val,
                          "error_abs": abs(val - ref), "error_rel_%": 100 * abs(val - ref) / abs(ref)})
    df = pd.DataFrame(baris)
    return df


def orde_empiris(df_konv: pd.DataFrame):
    """Kemiringan log(error) vs log(h) dengan regresi least squares sederhana."""
    hasil = {}
    for m, g in df_konv.groupby("metode"):
        g = g[g["error_abs"] > 0]
        if len(g) < 2:
            continue
        X = np.log(g["h_s"].to_numpy())
        Y = np.log(g["error_abs"].to_numpy())
        xm, ym = X.mean(), Y.mean()
        hasil[m] = float(((X - xm) * (Y - ym)).sum() / ((X - xm) ** 2).sum())
    return hasil


FUNGSI_UJI = {
    "sin(x) pada [0, pi]  (eksak = 2)": (np.sin, 0.0, np.pi, 2.0),
    "exp(x) pada [0, 1]  (eksak = e-1)": (np.exp, 0.0, 1.0, np.e - 1),
    "P(t)=24*2.5*(1-exp(-t/0.15)) pada [0, 2]  (eksak analitik)": (
        lambda t: 60 * (1 - np.exp(-t / 0.15)), 0.0, 2.0,
        60 * (2 - 0.15 * (1 - np.exp(-2 / 0.15)))),
}


def uji_fungsi_analitik(n_list=(4, 8, 16, 32, 64, 128)):
    baris = []
    for nama, (f, a, b, eks) in FUNGSI_UJI.items():
        for n in n_list:
            for m in ("Trapesium", "Simpson 1/3"):
                v = itg.integrasi_fungsi(f, a, b, n, m)
                baris.append({"fungsi": nama, "n": n, "h": (b - a) / n, "metode": m,
                              "hasil": v, "eksak": eks, "error_abs": abs(v - eks)})
    return pd.DataFrame(baris)


def holdout_interpolasi(t, y, metode_list, langkah=2):
    """Buang tiap sampel ganjil, interpolasi dari sisanya, bandingkan dengan
    nilai asli yang dibuang (residual)."""
    t = np.asarray(t, float)
    y = np.asarray(y, float)
    idx_latih = np.arange(0, len(t), langkah)
    if idx_latih[-1] != len(t) - 1:
        idx_latih = np.append(idx_latih, len(t) - 1)
    mask = np.ones(len(t), bool)
    mask[idx_latih] = False
    tq, yq = t[mask], y[mask]
    baris, residual = [], {}
    for m in metode_list:
        yp = ip.interpolasi(m, t[idx_latih], y[idx_latih], tq)
        r = yq - yp
        residual[m] = (tq, r)
        baris.append({"metode": m, "RMSE": float(np.sqrt(np.mean(r ** 2))),
                      "MAE": float(np.mean(np.abs(r))), "max_|residual|": float(np.max(np.abs(r)))})
    return pd.DataFrame(baris), residual


def leave_one_out(x, y, metode):
    """Tiap titik interior dihapus, lalu diprediksi dari titik lain."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    out = []
    for k in range(1, len(x) - 1):
        m = np.ones(len(x), bool)
        m[k] = False
        yp = ip.interpolasi(metode, x[m], y[m], np.array([x[k]]))[0]
        out.append({"x": x[k], "y_asli": y[k], "y_prediksi": yp, "residual": y[k] - yp})
    return pd.DataFrame(out)
