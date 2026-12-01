"""
Analisis efisiensi motor: daya, energi, efisiensi, rugi-rugi, model analitik.
Semua interpolasi & integrasi memanggil modul buatan sendiri.
"""
from __future__ import annotations

import io
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import integrasi as itg
from . import interpolasi as ip

G = 9.81


# ---------------------------------------------------------------------------
# Membaca CSV + metadata (#)
# ---------------------------------------------------------------------------
def baca_csv(sumber) -> tuple[pd.DataFrame, list[str]]:
    """Membaca CSV; baris diawali '#' dikembalikan sebagai metadata."""
    if isinstance(sumber, (bytes, bytearray)):
        teks = sumber.decode("utf-8", errors="replace")
    elif hasattr(sumber, "read"):
        raw = sumber.read()
        teks = raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else raw
    else:
        with open(sumber, encoding="utf-8") as f:
            teks = f.read()
    meta = [ln[1:].strip() for ln in teks.splitlines() if ln.startswith("#")]
    df = pd.read_csv(io.StringIO(teks), comment="#")
    df.columns = [c.strip() for c in df.columns]
    return df, meta


# ---------------------------------------------------------------------------
# Resampling ke grid seragam (wajib untuk Simpson)
# ---------------------------------------------------------------------------
def resample(df: pd.DataFrame, kolom_t: str, dt: float, metode: str) -> pd.DataFrame:
    t = df[kolom_t].to_numpy(float)
    n = int(np.floor((t[-1] - t[0]) / dt + 1e-9))
    tq = t[0] + dt * np.arange(n + 1)
    out = {kolom_t: tq}
    for c in df.columns:
        if c == kolom_t or not np.issubdtype(df[c].dtype, np.number):
            continue
        out[c] = ip.interpolasi(metode, t, df[c].to_numpy(float), tq)
    return pd.DataFrame(out)


# ---------------------------------------------------------------------------
# Model analitik steady-state motor DC (pembanding interpolasi kurva eta)
# ---------------------------------------------------------------------------
def motor_dc_steady(T, prm: dict, V: float | None = None):
    """Steady state:  V = R I + Ke w ;  Kt I = b w + Tc + T
    -> w = (V - R (T+Tc)/Kt) / (Ke + R b / Kt),   I = (T + Tc + b w)/Kt
    eta = T w / (V I)"""
    V = prm["V_rated"] if V is None else V
    R, Kt, Ke, b, Tc = prm["R"], prm["Kt"], prm["Ke"], prm["b"], prm["Tc"]
    T = np.asarray(T, dtype=float)
    w = (V - R * (T + Tc) / Kt) / (Ke + R * b / Kt)
    I = (T + Tc + b * w) / Kt
    Pin = V * I
    Pout = T * w
    eta = np.where(Pin > 0, Pout / Pin, np.nan)
    return {"w": w, "I": I, "P_in": Pin, "P_out": Pout, "eta": eta}


# ---------------------------------------------------------------------------
# Perhitungan utama
# ---------------------------------------------------------------------------
@dataclass
class HasilAnalisis:
    df: pd.DataFrame                 # time-series + kolom turunan
    E_in: float
    E_out: float
    eta: float
    E_cu: float | None
    E_lain: float | None
    E_angkat: float | None
    metode_int: str
    metode_interp: str
    jejak: dict = field(default_factory=dict)


def hitung(df: pd.DataFrame, peta: dict, prm: dict | None, metode_int: str,
           metode_interp: str, dt: float | None = None,
           ambang_eta: float = 0.05) -> HasilAnalisis:
    """peta: nama kolom untuk t, V, I, w, T (+opsional load, v_belt)."""
    t_c = peta["t"]
    d = df.copy()
    perlu_resample = (dt is not None) or (not itg.seragam(d[t_c].to_numpy(float)))
    if perlu_resample:
        if dt is None:
            dt = float(np.median(np.diff(d[t_c].to_numpy(float))))
        d = resample(d, t_c, dt, metode_interp)

    t = d[t_c].to_numpy(float)
    V = d[peta["V"]].to_numpy(float)
    I = d[peta["I"]].to_numpy(float)
    w = d[peta["w"]].to_numpy(float)
    if peta.get("w_satuan") == "rpm":
        w = w * 2 * np.pi / 60
    T = d[peta["T"]].to_numpy(float)

    P_in = V * I
    P_out = T * w
    eta_inst = np.full_like(P_in, np.nan)
    ok = P_in > ambang_eta * np.nanmax(P_in)
    eta_inst[ok] = P_out[ok] / P_in[ok]

    E_in = itg.integrasi(metode_int, t, P_in)
    E_out = itg.integrasi(metode_int, t, P_out)

    hasil = pd.DataFrame({
        "t_s": t, "V_volt": V, "I_amp": I, "omega_rad_s": w, "rpm": w * 60 / (2 * np.pi),
        "torque_Nm": T, "P_in_W": P_in, "P_out_W": P_out, "P_loss_W": P_in - P_out,
        "eta_inst": eta_inst,
        "E_in_kum_J": itg.trapesium_kumulatif(t, P_in),
        "E_out_kum_J": itg.trapesium_kumulatif(t, P_out),
    })

    E_cu = E_lain = E_angkat = None
    if prm is not None and "R" in prm:
        P_cu = prm["R"] * I ** 2
        E_cu = itg.integrasi(metode_int, t, P_cu)
        E_lain = E_in - E_out - E_cu
        hasil["P_cu_W"] = P_cu
    if peta.get("load") and peta.get("v_belt") and prm is not None and "theta_rad" in prm:
        m = d[peta["load"]].to_numpy(float)
        v = d[peta["v_belt"]].to_numpy(float)
        P_angkat = m * G * np.sin(prm["theta_rad"]) * v
        E_angkat = itg.integrasi(metode_int, t, P_angkat)
        hasil["load_kg"] = m
        hasil["v_belt_m_s"] = v
        hasil["P_angkat_W"] = P_angkat

    _, jejak_int = (itg.simpson13(t, P_in, jejak=True) if metode_int == "Simpson 1/3"
                    else itg.trapesium(t, P_in, jejak=True))
    return HasilAnalisis(hasil, E_in, E_out, E_out / E_in if E_in else np.nan,
                         E_cu, E_lain, E_angkat, metode_int, metode_interp,
                         {"integrasi_P_in": jejak_int, "resample": perlu_resample, "dt": dt})


# ---------------------------------------------------------------------------
# Kurva efisiensi dari data uji beban (interpolasi)
# ---------------------------------------------------------------------------
def kurva_efisiensi(sweep: pd.DataFrame, metode: str, n_titik: int = 400):
    T = sweep["torque_Nm"].to_numpy(float)
    eta = (sweep["P_out_W"] / sweep["P_in_W"]).to_numpy(float)
    Tq = np.linspace(T.min(), T.max(), n_titik)
    eta_q = ip.interpolasi(metode, T, eta, Tq)
    k = int(np.nanargmax(eta_q))
    return {"T": T, "eta": eta, "Tq": Tq, "eta_q": eta_q,
            "T_opt": Tq[k], "eta_opt": eta_q[k]}
