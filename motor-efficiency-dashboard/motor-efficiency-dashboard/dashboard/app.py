"""
MotorEfficiency Dashboard - Sistem Analisis Efisiensi Motor Listrik
Studi kasus: motor DC penggerak konveyor (data dari simulasi MATLAB).

Jalankan:  streamlit run app.py
"""
from __future__ import annotations

import datetime as dt
import json
import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from numerik import analisis as an
from numerik import integrasi as itg
from numerik import interpolasi as ip
from numerik import validasi as va

st.set_page_config(page_title="MotorEfficiency Dashboard", page_icon="⚙️", layout="wide")

st.markdown("""
<style>
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0E1A2B 0%, #17406B 100%);
}
[data-testid="stSidebar"] * { color: #F3EFE6 !important; }

h1 {
    background: linear-gradient(90deg, #0F9D8F, #F5A524);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    font-weight: 800;
}
h2, h3 { color: #17406B; }

[data-testid="stMetric"] {
    background: #FFFFFF;
    border-radius: 16px;
    padding: 16px 20px;
    border-left: 6px solid #F5A524;
    box-shadow: 0 6px 18px rgba(14, 26, 43, 0.10);
}
[data-testid="stMetricLabel"] { color: #5B6B7F; }
[data-testid="stMetricValue"] { color: #0E1A2B; font-weight: 700; }

.block-container { padding-top: 2rem; }
</style>
""", unsafe_allow_html=True)

DIR = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(DIR, "data")

# Palet kategorikal (urutan tetap) - tervalidasi untuk buta warna
C = {"biru": "#2a78d6", "oranye": "#eb6834", "aqua": "#1baf7a", "kuning": "#eda100",
     "magenta": "#e87ba4", "hijau": "#008300", "ungu": "#6250d6", "abu": "#8a8984"}
WARNA_METODE = {"Linier": C["biru"], "Lagrange lokal orde 2": C["oranye"],
                "Lagrange lokal orde 3": C["aqua"], "Spline kubik natural": C["ungu"],
                "Lagrange global": C["magenta"], "Trapesium": C["biru"], "Simpson 1/3": C["oranye"]}
METODE_INTERP = list(ip.METODE.keys())
METODE_INT = list(itg.METODE.keys())
MENU = ["Overview", "Data Management", "Numerical Computation", "Visualization",
        "Evaluation", "Engineering Interpretation", "Report"]


def gaya(fig, judul=None, x=None, y=None, tinggi=340):
    fig.update_layout(template="plotly_white", height=tinggi, title=judul,
                      margin=dict(l=60, r=20, t=50 if judul else 20, b=50),
                      hovermode="x unified", legend=dict(orientation="h", y=-0.22))
    if x:
        fig.update_xaxes(title=x)
    if y:
        fig.update_yaxes(title=y)
    return fig


# ---------------------------------------------------------------------------
# State & data contoh
# ---------------------------------------------------------------------------
def muat_contoh():
    df, meta = an.baca_csv(os.path.join(DATA, "data_konveyor.csv"))
    ref, _ = an.baca_csv(os.path.join(DATA, "referensi_energi.csv"))
    prm, _ = an.baca_csv(os.path.join(DATA, "parameter_motor.csv"))
    sw, meta_sw = an.baca_csv(os.path.join(DATA, "data_uji_beban.csv"))
    st.session_state.update(
        df=df, meta=meta, ref=ref.iloc[0].to_dict(), prm=prm.iloc[0].to_dict(), sweep=sw,
        label="Simulasi (MATLAB)", nama_file="data_konveyor.csv (contoh)",
        peta=dict(t="t_s", V="V_volt", I="I_amp", w="omega_rad_s", w_satuan="rad/s",
                  T="torque_Nm", load="load_kg", v_belt="v_belt_m_s"),
        hasil=None)


if "df" not in st.session_state:
    muat_contoh()
st.session_state.setdefault("metode_int", "Simpson 1/3")
st.session_state.setdefault("metode_interp", "Spline kubik natural")
st.session_state.setdefault("metode_kurva", "Spline kubik natural")
st.session_state.setdefault("dt_resample", None)


def hasil_terkini():
    """Hitung ulang bila belum ada (dipanggil dari halaman mana pun)."""
    ss = st.session_state
    if ss.get("hasil") is None:
        ss.hasil = an.hitung(ss.df, ss.peta, ss.prm, ss.metode_int, ss.metode_interp,
                             dt=ss.dt_resample)
        ss.kurva = (an.kurva_efisiensi(ss.sweep, ss.metode_kurva)
                    if ss.get("sweep") is not None else None)
    return ss.hasil


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### ⚙️ MotorEfficiency")
    st.caption("Sistem Analisis Efisiensi Motor Listrik  \nStudi kasus: motor konveyor")
    menu = st.radio("Menu", MENU, label_visibility="collapsed")
    st.divider()
    st.caption(f"**Data aktif:** {st.session_state.nama_file}")
    st.caption(f"**Label sumber:** {st.session_state.label}")
    st.caption(f"Integrasi: {st.session_state.metode_int}  \n"
               f"Interpolasi: {st.session_state.metode_interp}")


# ---------------------------------------------------------------------------
# 1. OVERVIEW
# ---------------------------------------------------------------------------
def hal_overview():
    st.title("MotorEfficiency Dashboard")
    st.markdown("**Sistem Analisis Efisiensi Motor Listrik** · Kontrol & Mekatronika · NRP RPL-18")
    st.image(os.path.join(DIR, "banner_motor.gif"), use_container_width=True)
    
    h = hasil_terkini()
    c = st.columns(4)
    c[0].metric("Energi listrik masuk", f"{h.E_in:,.1f} J")
    c[1].metric("Energi mekanik keluar", f"{h.E_out:,.1f} J")
    c[2].metric("Efisiensi siklus η", f"{100 * h.eta:.2f} %")
    c[3].metric("Energi hilang", f"{h.E_in - h.E_out:,.1f} J")

    st.subheader("Perumusan masalah")
    st.markdown("""
Motor DC 24 V menggerakkan **konveyor sabuk miring** (8°) lewat gearbox 20:1. Beban berubah
setiap kali kotak barang masuk/keluar sabuk, dan tegangan diatur (soft start, mode lambat,
soft stop). Pertanyaannya: **berapa energi yang benar-benar diubah menjadi kerja mekanik,
berapa yang hilang, dan apakah motor bekerja dekat titik efisiensi maksimumnya?**

| Variabel | Simbol | Satuan | Peran |
|---|---|---|---|
| Tegangan suplai | V(t) | V | input listrik |
| Arus jangkar | I(t) | A | input listrik |
| Kecepatan sudut motor | ω(t) | rad/s | output mekanik |
| Torsi poros | T(t) | N·m | output mekanik |
| Massa beban di sabuk | m(t) | kg | gangguan / beban |

**Model numerik**

- Daya masuk P_in = V·I, daya keluar P_out = T·ω, efisiensi sesaat η(t) = P_out/P_in
- Energi E = ∫ P(t) dt → **integrasi numerik** (Trapesium, Simpson 1/3, ditulis sendiri)
- Efisiensi siklus η = E_out / E_in
- Data sampling tidak seragam atau hilang → **interpolasi** (linier, Lagrange, spline kubik natural) ke grid seragam
- Kurva η(T) dari 9 titik uji beban → **interpolasi** untuk mencari titik efisiensi maksimum

**Batas operasi:** 0 sampai 24 V, torsi poros 0 sampai 0,7 N·m, arus di bawah 11 A, kecepatan sampai sekitar 3.500 rpm.
""")
    st.subheader("Alur sistem MATLAB → Python")
    st.markdown("""
```
MATLAB (main_konveyor.m)                         Python (app.py, Streamlit)
 ├─ model motor DC + konveyor (RK4 manual)        ├─ Data Management : upload/validasi CSV
 ├─ animasi konveyor + grafik real-time   ──CSV──▶ ├─ Numerical Comp. : interpolasi + integrasi
 ├─ data_konveyor.csv   (V, I, ω, T @50 Hz)        ├─ Visualization   : grafik interaktif
 ├─ referensi_energi.csv (grid halus 0,1 ms)       ├─ Evaluation      : error vs referensi
 └─ data_uji_beban.csv  (kurva η uji dyno)         └─ Report          : ekspor CSV / HTML
```
""")
    st.info("Label data jujur: dataset contoh adalah **DATA SIMULASI** dari MATLAB, bukan "
            "hasil pengukuran. Ganti dengan data riil di menu Data Management bila tersedia.")


# ---------------------------------------------------------------------------
# 2. DATA MANAGEMENT
# ---------------------------------------------------------------------------
def hal_data():
    ss = st.session_state
    st.header("Data Management")
    tab1, tab2, tab3 = st.tabs(["Sumber data", "Pemetaan kolom & preprocessing", "Pratinjau & kualitas"])

    with tab1:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Data time-series (wajib)**: kolom waktu, V, I, kecepatan, torsi")
            up = st.file_uploader("Upload CSV hasil MATLAB / pengukuran", type=["csv"], key="up_ts")
            label = st.selectbox("Label sumber data (wajib jujur)",
                                 ["Simulasi (MATLAB)", "Riil percobaan", "Dataset publik"],
                                 index=["Simulasi (MATLAB)", "Riil percobaan", "Dataset publik"].index(ss.label))
            if up is not None and st.button("Gunakan file ini", type="primary"):
                df, meta = an.baca_csv(up)
                ss.update(df=df, meta=meta, nama_file=up.name, label=label, hasil=None)
                kol = list(df.columns)
                tebak = lambda *k: next((c for c in kol if any(s in c.lower() for s in k)), kol[0])
                ss.peta = dict(t=tebak("t_s", "time", "waktu", "t"), V=tebak("v_volt", "volt", "teg"),
                               I=tebak("i_amp", "amp", "arus", "current"),
                               w=tebak("omega", "rad", "rpm", "speed"),
                               w_satuan="rpm" if "rpm" in tebak("omega", "rad", "rpm", "speed").lower() else "rad/s",
                               T=tebak("torque", "torsi", "nm"),
                               load=next((c for c in kol if "load" in c.lower()), None),
                               v_belt=next((c for c in kol if "belt" in c.lower() and "v" in c.lower()), None))
                st.success(f"{up.name} dimuat: {len(df)} baris. Periksa pemetaan kolom di tab berikutnya.")
            if label != ss.label:
                ss.label = label
            if st.button("Kembalikan ke data contoh (simulasi MATLAB)"):
                muat_contoh()
                st.rerun()
        with c2:
            st.markdown("**File pendukung (opsional)**")
            up_ref = st.file_uploader("referensi_energi.csv (validasi)", type=["csv"], key="up_ref")
            up_prm = st.file_uploader("parameter_motor.csv (R, Kt, ...)", type=["csv"], key="up_prm")
            up_sw = st.file_uploader("data_uji_beban.csv (kurva η)", type=["csv"], key="up_sw")
            if st.button("Muat file pendukung"):
                if up_ref:
                    ss.ref = an.baca_csv(up_ref)[0].iloc[0].to_dict()
                if up_prm:
                    ss.prm = an.baca_csv(up_prm)[0].iloc[0].to_dict()
                if up_sw:
                    ss.sweep = an.baca_csv(up_sw)[0]
                ss.hasil = None
                st.success("File pendukung dimuat.")
        if ss.meta:
            st.markdown("**Metadata dari header CSV:**")
            st.code("\n".join(ss.meta))

    with tab2:
        df = ss.df
        kol = list(df.columns)
        p = dict(ss.peta)
        c = st.columns(3)
        p["t"] = c[0].selectbox("Waktu [s]", kol, index=kol.index(p["t"]))
        p["V"] = c[1].selectbox("Tegangan [V]", kol, index=kol.index(p["V"]))
        p["I"] = c[2].selectbox("Arus [A]", kol, index=kol.index(p["I"]))
        c = st.columns(3)
        p["w"] = c[0].selectbox("Kecepatan", kol, index=kol.index(p["w"]))
        p["w_satuan"] = c[1].radio("Satuan kecepatan", ["rad/s", "rpm"],
                                   index=["rad/s", "rpm"].index(p.get("w_satuan", "rad/s")), horizontal=True)
        p["T"] = c[2].selectbox("Torsi poros [N·m]", kol, index=kol.index(p["T"]))
        opsi = ["(tidak ada)"] + kol
        c = st.columns(3)
        lo = c[0].selectbox("Massa beban [kg] (opsional)", opsi,
                            index=opsi.index(p["load"]) if p.get("load") in kol else 0)
        vb = c[1].selectbox("Kecepatan sabuk [m/s] (opsional)", opsi,
                            index=opsi.index(p["v_belt"]) if p.get("v_belt") in kol else 0)
        p["load"] = None if lo == "(tidak ada)" else lo
        p["v_belt"] = None if vb == "(tidak ada)" else vb

        st.markdown("**Preprocessing**")
        t = df[p["t"]].to_numpy(float)
        h = np.diff(t)
        st.write(f"Jumlah sampel {len(t)}, durasi {t[-1] - t[0]:.2f} s, "
                 f"Δt median {np.median(h):.4f} s, grid seragam: **{itg.seragam(t)}**")
        cc = st.columns(2)
        pakai_dt = cc[0].checkbox("Resampling ke Δt tertentu (interpolasi)", value=ss.dt_resample is not None)
        dt_val = cc[1].number_input("Δt resampling [s]", 0.001, 1.0,
                                    float(ss.dt_resample or round(float(np.median(h)), 4)), format="%.4f")
        st.markdown("**Skenario uji: data hilang / sampling tidak seragam**")
        cc = st.columns(2)
        pct = cc[0].slider("Hapus acak sampel (%)", 0, 60, 0,
                           help="Mensimulasikan paket data hilang. Dashboard akan menginterpolasi "
                                "kembali ke grid seragam sebelum integrasi Simpson.")
        if cc[1].button("Terapkan pemetaan & preprocessing", type="primary"):
            if pct > 0:
                rng = np.random.default_rng(18)
                n = len(df)
                buang = rng.choice(np.arange(1, n - 1), size=int(pct / 100 * (n - 2)), replace=False)
                ss.df = df.drop(df.index[buang]).reset_index(drop=True)
                ss.nama_file = f"{ss.nama_file} (−{pct}% sampel)"
            ss.peta = p
            ss.dt_resample = dt_val if (pakai_dt or pct > 0) else None
            ss.hasil = None
            st.success("Diterapkan. Buka menu Numerical Computation.")

    with tab3:
        df = ss.df
        st.dataframe(df.head(200), width="stretch", height=300)
        st.markdown("**Statistik deskriptif**")
        st.dataframe(df.describe().T, width="stretch")
        n_nan = int(df.isna().sum().sum())
        st.write(f"Nilai kosong (NaN): **{n_nan}**")
        if n_nan:
            st.warning("Ada NaN. Baris dengan NaN akan dibuang saat komputasi.")


# ---------------------------------------------------------------------------
# 3. NUMERICAL COMPUTATION
# ---------------------------------------------------------------------------
def hal_komputasi():
    ss = st.session_state
    st.header("Numerical Computation")
    c = st.columns(3)
    mi = c[0].selectbox("Metode integrasi (energi)", METODE_INT, index=METODE_INT.index(ss.metode_int))
    mp = c[1].selectbox("Metode interpolasi (resampling)", METODE_INTERP,
                        index=METODE_INTERP.index(ss.metode_interp))
    mk = c[2].selectbox("Interpolasi kurva η(T)", METODE_INTERP + ["Lagrange global"],
                        index=(METODE_INTERP + ["Lagrange global"]).index(ss.metode_kurva))
    if (mi, mp, mk) != (ss.metode_int, ss.metode_interp, ss.metode_kurva) or st.button("Hitung ulang"):
        ss.metode_int, ss.metode_interp, ss.metode_kurva = mi, mp, mk
        ss.df = ss.df.dropna().reset_index(drop=True)
        ss.hasil = None
    h = hasil_terkini()

    st.subheader("1 · Energi dan efisiensi siklus")
    c = st.columns(4)
    c[0].metric("E_in = ∫V·I dt", f"{h.E_in:,.3f} J")
    c[1].metric("E_out = ∫T·ω dt", f"{h.E_out:,.3f} J")
    c[2].metric("η = E_out/E_in", f"{100 * h.eta:.3f} %")
    if h.E_cu is not None:
        c[3].metric("Rugi tembaga ∫R·I² dt", f"{h.E_cu:,.2f} J")
    if h.jejak["resample"]:
        st.caption(f"Data di-resample ke Δt = {h.jejak['dt']:.4f} s dengan {h.metode_interp} "
                   "sebelum diintegrasi.")

    st.subheader("2 · Jejak langkah integrasi (P_in)")
    j = h.jejak["integrasi_P_in"]
    if isinstance(j, dict):
        tab = pd.DataFrame(j)
        st.latex(r"I=\sum_{i}\frac{h_i}{2}\,(y_i+y_{i+1})")
    else:
        tab = pd.DataFrame(j, columns=["t_awal", "t_akhir", "aturan", "kontribusi_J"])
        st.latex(r"I=\frac{h}{3}\left[y_0+4\sum y_{ganjil}+2\sum y_{genap}+y_n\right]"
                 r"\quad(\text{sisa ganjil: } \tfrac{3h}{8}[y_0+3y_1+3y_2+y_3])")
    tab["kumulatif_J"] = tab.iloc[:, -1].cumsum()
    st.dataframe(tab.head(25), width="stretch", height=280)
    st.caption(f"Menampilkan 25 dari {len(tab)} segmen. Jumlah semua segmen = {tab.iloc[-1]['kumulatif_J']:.4f} J.")

    st.subheader("3 · Jejak interpolasi")
    df = h.df
    c = st.columns([1, 2])
    tq = c[0].number_input("Evaluasi pada t =", float(df.t_s.iloc[1]), float(df.t_s.iloc[-2]), 13.507, format="%.3f")
    t0 = ss.df[ss.peta["t"]].to_numpy(float)
    i0 = ss.df[ss.peta["I"]].to_numpy(float)
    k = int(np.clip(np.searchsorted(t0, tq) - 2, 0, len(t0) - 4))
    xn, yn = t0[k:k + 4], i0[k:k + 4]
    L = ip.basis_lagrange(xn, [tq])[0]
    c[0].markdown(f"Lagrange kubik (4 titik terdekat) untuk arus I(t):  \n**I({tq:.3f}) = {np.dot(L, yn):.5f} A**")
    c[1].dataframe(pd.DataFrame({"t_j": xn, "I_j": yn, "L_j(t)": L, "L_j·I_j": L * yn}),
                   width="stretch")
    sp = ip.SplineKubikNatural(xn if len(t0) < 6 else t0[max(0, k - 3):k + 7],
                               yn if len(t0) < 6 else i0[max(0, k - 3):k + 7])
    with st.expander("Koefisien spline kubik natural (10 segmen sekitar t)"):
        st.latex(r"S_i(t)=a_i+b_i(t-t_i)+c_i(t-t_i)^2+d_i(t-t_i)^3,\quad "
                 r"h_{i-1}M_{i-1}+2(h_{i-1}+h_i)M_i+h_iM_{i+1}=6\Delta")
        st.dataframe(pd.DataFrame(sp.tabel_koefisien()), width="stretch")
        st.caption("Sistem tridiagonal untuk M_i diselesaikan dengan algoritma Thomas (numerik/interpolasi.py).")

    if ss.get("kurva") is not None:
        st.subheader("4 · Kurva efisiensi η(T) dari 9 titik uji beban")
        kv = ss.kurva
        T_avg = float(np.mean(df.torque_Nm[df.P_in_W > 0.05 * df.P_in_W.max()]))
        eta_avg = float(ip.interpolasi(ss.metode_kurva, kv["T"], kv["eta"], np.array([T_avg]))[0])
        c = st.columns(3)
        c[0].metric("Torsi efisiensi maksimum", f"{kv['T_opt']:.3f} N·m")
        c[1].metric("η maksimum (interpolasi)", f"{100 * kv['eta_opt']:.2f} %")
        c[2].metric(f"η pada torsi rata-rata konveyor ({T_avg:.3f} N·m)", f"{100 * eta_avg:.2f} %")
        ss.T_avg, ss.eta_avg = T_avg, eta_avg


# ---------------------------------------------------------------------------
# 4. VISUALIZATION
# ---------------------------------------------------------------------------
def hal_visual():
    ss = st.session_state
    st.header("Visualization")
    h = hasil_terkini()
    d = h.df
    c = st.columns(2)
    f = go.Figure(go.Scatter(x=d.t_s, y=d.V_volt, line=dict(color=C["biru"], width=2), name="V"))
    c[0].plotly_chart(gaya(f, "Tegangan suplai", "t [s]", "V [V]"), width="stretch")
    f = go.Figure(go.Scatter(x=d.t_s, y=d.I_amp, line=dict(color=C["oranye"], width=2), name="I"))
    c[1].plotly_chart(gaya(f, "Arus jangkar", "t [s]", "I [A]"), width="stretch")
    c = st.columns(2)
    f = go.Figure(go.Scatter(x=d.t_s, y=d.rpm, line=dict(color=C["aqua"], width=2), name="n"))
    c[0].plotly_chart(gaya(f, "Kecepatan motor", "t [s]", "n [rpm]"), width="stretch")
    f = go.Figure(go.Scatter(x=d.t_s, y=d.torque_Nm, line=dict(color=C["ungu"], width=2), name="T"))
    c[1].plotly_chart(gaya(f, "Torsi poros", "t [s]", "T [N·m]"), width="stretch")

    f = go.Figure()
    f.add_scatter(x=d.t_s, y=d.P_in_W, name="P_in = V·I", line=dict(color=C["biru"], width=2))
    f.add_scatter(x=d.t_s, y=d.P_out_W, name="P_out = T·ω", line=dict(color=C["oranye"], width=2))
    if "P_cu_W" in d:
        f.add_scatter(x=d.t_s, y=d.P_cu_W, name="Rugi tembaga R·I²", line=dict(color=C["aqua"], width=2))
    st.plotly_chart(gaya(f, "Daya masuk, daya keluar, rugi tembaga", "t [s]", "Daya [W]", 380),
                    width="stretch")

    c = st.columns(2)
    f = go.Figure()
    f.add_scatter(x=d.t_s, y=d.E_in_kum_J, name="E_in(t)", line=dict(color=C["biru"], width=2))
    f.add_scatter(x=d.t_s, y=d.E_out_kum_J, name="E_out(t)", line=dict(color=C["oranye"], width=2))
    c[0].plotly_chart(gaya(f, "Energi kumulatif (trapesium kumulatif)", "t [s]", "Energi [J]"),
                      width="stretch")
    f = go.Figure(go.Scatter(x=d.t_s, y=100 * d.eta_inst, line=dict(color=C["magenta"], width=2), name="η"))
    f.add_hline(y=100 * h.eta, line_dash="dash", line_color=C["abu"],
                annotation_text=f"η siklus {100 * h.eta:.1f}%")
    c[1].plotly_chart(gaya(f, "Efisiensi sesaat", "t [s]", "η [%]"), width="stretch")

    if ss.get("kurva") is not None:
        kv = ss.kurva
        f = go.Figure()
        m = d.P_in_W > 0.05 * d.P_in_W.max()
        f.add_scatter(x=d.torque_Nm[m], y=100 * d.eta_inst[m], mode="markers", name="Titik operasi konveyor",
                      marker=dict(color=C["abu"], size=5, opacity=0.35))
        f.add_scatter(x=kv["Tq"], y=100 * kv["eta_q"], name=f"Interpolasi ({ss.metode_kurva})",
                      line=dict(color=C["ungu"], width=2))
        f.add_scatter(x=kv["T"], y=100 * kv["eta"], mode="markers", name="Titik uji beban",
                      marker=dict(color=C["oranye"], size=10, line=dict(color="white", width=2)))
        f.add_scatter(x=[kv["T_opt"]], y=[100 * kv["eta_opt"]], mode="markers+text", name="η maks",
                      text=[f"η maks {100 * kv['eta_opt']:.1f}%"], textposition="top center",
                      marker=dict(color=C["hijau"], size=12, symbol="star"))
        f.update_layout(hovermode="closest")
        st.plotly_chart(gaya(f, "Peta efisiensi: kurva η(T) vs titik operasi konveyor",
                             "Torsi poros T [N·m]", "η [%]", 420), width="stretch")


# ---------------------------------------------------------------------------
# 5. EVALUATION
# ---------------------------------------------------------------------------
def hal_evaluasi():
    ss = st.session_state
    st.header("Evaluation")
    h = hasil_terkini()
    d = h.df
    ref = ss.get("ref")

    st.subheader("A · Energi vs referensi MATLAB (grid halus 0,1 ms) dan pustaka NumPy")
    trapz_lib = getattr(np, "trapezoid", None) or np.trapz
    baris = []
    for m in METODE_INT:
        e_in = itg.integrasi(m, d.t_s.to_numpy(), d.P_in_W.to_numpy())
        e_out = itg.integrasi(m, d.t_s.to_numpy(), d.P_out_W.to_numpy())
        baris.append({"metode": m + " (buatan sendiri)", "E_in [J]": e_in, "E_out [J]": e_out,
                      "η [%]": 100 * e_out / e_in})
    baris.append({"metode": "numpy.trapezoid (pustaka, cek silang)",
                  "E_in [J]": trapz_lib(d.P_in_W, d.t_s), "E_out [J]": trapz_lib(d.P_out_W, d.t_s),
                  "η [%]": 100 * trapz_lib(d.P_out_W, d.t_s) / trapz_lib(d.P_in_W, d.t_s)})
    tb = pd.DataFrame(baris)
    if ref:
        tb["error E_in [J]"] = tb["E_in [J]"] - ref["E_in_J"]
        tb["error rel E_in [%]"] = 100 * tb["error E_in [J]"] / ref["E_in_J"]
        tb["error E_out [J]"] = tb["E_out [J]"] - ref["E_out_J"]
        tb["error η [poin %]"] = tb["η [%]"] - 100 * ref["eta_total"]
        st.write(f"Referensi MATLAB: E_in = **{ref['E_in_J']:.4f} J**, E_out = **{ref['E_out_J']:.4f} J**, "
                 f"η = **{100 * ref['eta_total']:.4f} %** (residual neraca energi "
                 f"{ref['residual_neraca_J']:.1e} J)")
    else:
        st.info("Tidak ada file referensi: hanya cek silang terhadap pustaka.")
    st.dataframe(tb.style.format(precision=5), width="stretch")

    if ref:
        st.subheader("B · Konvergensi terhadap ukuran langkah h (data didesimasi)")
        kv = va.konvergensi_data(d.t_s, d.P_in_W, ref["E_in_J"])
        orde = va.orde_empiris(kv)
        f = go.Figure()
        for m, g in kv.groupby("metode"):
            f.add_scatter(x=g.h_s, y=g.error_abs, mode="lines+markers", name=f"{m} (orde ≈ {orde.get(m, np.nan):.2f})",
                          line=dict(color=WARNA_METODE[m], width=2), marker=dict(size=8))
        f.update_xaxes(type="log")
        f.update_yaxes(type="log")
        st.plotly_chart(gaya(f, "Error E_in vs h (log-log)", "h [s]", "|error| [J]", 380),
                        width="stretch")
        st.caption("Data simulasi konveyor memiliki perubahan beban mendadak (kotak masuk) sehingga P(t) tidak "
                   "mulus; orde empiris Simpson turun mendekati 2. Uji C memperlihatkan orde teoretis pada fungsi mulus.")

    st.subheader("C · Uji pada fungsi analitik (orde teoretis)")
    ua = va.uji_fungsi_analitik()
    fs = st.selectbox("Fungsi uji", ua.fungsi.unique())
    g = ua[ua.fungsi == fs]
    f = go.Figure()
    for m, gg in g.groupby("metode"):
        f.add_scatter(x=gg.h, y=gg.error_abs, mode="lines+markers", name=m,
                      line=dict(color=WARNA_METODE[m], width=2), marker=dict(size=8))
    f.update_xaxes(type="log")
    f.update_yaxes(type="log")
    c = st.columns([3, 2])
    c[0].plotly_chart(gaya(f, "Error vs h (Trapesium ~ h², Simpson ~ h⁴)", "h", "|error|", 360),
                      width="stretch")
    c[1].dataframe(g.pivot(index="n", columns="metode", values="error_abs").style.format("{:.3e}"),
                   width="stretch")

    st.subheader("D · Interpolasi time-series: uji hold-out (residual)")
    sig = st.selectbox("Sinyal", ["I_amp", "rpm", "torque_Nm", "P_in_W"])
    tb_h, res = va.holdout_interpolasi(d.t_s.to_numpy(), d[sig].to_numpy(), METODE_INTERP)
    c = st.columns([2, 3])
    c[0].dataframe(tb_h.style.format(precision=5), width="stretch")
    f = go.Figure()
    for m, (tq, r) in res.items():
        f.add_scatter(x=tq, y=r, name=m, line=dict(color=WARNA_METODE[m], width=1.5))
    c[1].plotly_chart(gaya(f, f"Residual {sig} (sampel ganjil dihapus lalu diinterpolasi)", "t [s]", "residual"),
                      width="stretch")

    if ss.get("sweep") is not None and ss.get("prm"):
        st.subheader("E · Interpolasi kurva η(T) vs rumus analitik motor DC")
        st.latex(r"\omega=\frac{V-R(T+T_c)/K_t}{K_e+Rb/K_t},\quad I=\frac{T+T_c+b\omega}{K_t},"
                 r"\quad \eta=\frac{T\omega}{VI}")
        T = ss.sweep.torque_Nm.to_numpy()
        eta_pt = (ss.sweep.P_out_W / ss.sweep.P_in_W).to_numpy()
        Tq = np.linspace(T.min(), T.max(), 400)
        eta_a = an.motor_dc_steady(Tq, ss.prm)["eta"]
        f = go.Figure()
        f.add_scatter(x=Tq, y=100 * eta_a, name="Analitik (referensi)", line=dict(color=C["abu"], width=4))
        rows = []
        for m in METODE_INTERP + ["Lagrange global"]:
            e = ip.interpolasi(m, T, eta_pt, Tq)
            f.add_scatter(x=Tq, y=100 * e, name=m, line=dict(color=WARNA_METODE[m], width=2))
            loo = va.leave_one_out(T, eta_pt, m)
            rows.append({"metode": m, "max |error| vs analitik [poin %]": 100 * np.max(np.abs(e - eta_a)),
                         "RMSE vs analitik [poin %]": 100 * np.sqrt(np.mean((e - eta_a) ** 2)),
                         "RMSE leave-one-out [poin %]": 100 * np.sqrt(np.mean(loo.residual ** 2))})
        f.add_scatter(x=T, y=100 * eta_pt, mode="markers", name="Titik uji", marker=dict(color="black", size=9))
        f.update_yaxes(range=[0, 100])
        f.update_layout(hovermode="closest")
        st.plotly_chart(gaya(f, "η(T): interpolasi 9 titik vs analitik", "T [N·m]", "η [%]", 420),
                        width="stretch")
        tb_e = pd.DataFrame(rows)
        st.dataframe(tb_e.style.format(precision=3), width="stretch")
        terbaik = tb_e.loc[tb_e["RMSE vs analitik [poin %]"].idxmin(), "metode"]
        st.caption(f"Lagrange global derajat {len(T) - 1} pada titik tidak seragam berosilasi (fenomena Runge). "
                   f"Error terkecil terhadap rumus analitik: {terbaik}.")

    if h.E_cu is not None and ref:
        st.subheader("F · Neraca energi")
        st.write(f"E_in − E_out − E_cu = **{h.E_lain:.3f} J** (rugi gesek + energi tersimpan). "
                 f"Referensi rugi gesek MATLAB = **{ref['E_fric_J']:.3f} J**, selisih "
                 f"{h.E_lain - ref['E_fric_J']:.3f} J.")


# ---------------------------------------------------------------------------
# 6. ENGINEERING INTERPRETATION
# ---------------------------------------------------------------------------
def teks_interpretasi(ss, h):
    d = h.df
    poin = []
    poin.append(f"Selama {d.t_s.iloc[-1]:.1f} s operasi, motor menyerap **{h.E_in:,.1f} J** energi listrik "
                f"dan menyerahkan **{h.E_out:,.1f} J** ke poros, sehingga efisiensi siklus **{100 * h.eta:.1f} %**. "
                f"Sisanya **{h.E_in - h.E_out:,.1f} J** menjadi panas.")
    if h.E_cu is not None:
        poin.append(f"Rugi tembaga (R·I²) = **{h.E_cu:,.1f} J** ({100 * h.E_cu / (h.E_in - h.E_out):.0f} % dari total rugi); "
                    f"rugi gesek/inti ≈ **{h.E_lain:,.1f} J**. Rugi tembaga naik kuadratik terhadap arus, "
                    "jadi beban puncak (kotak berat) paling mahal secara energi.")
    if h.E_angkat is not None:
        poin.append(f"Energi potensial yang diberikan ke barang (m·g·sinθ·v) ≈ **{h.E_angkat:,.1f} J**, artinya "
                    f"efisiensi sistem dari listrik ke kerja mengangkat barang ≈ **{100 * h.E_angkat / h.E_in:.1f} %** "
                    "(sisanya hilang di motor, gearbox, dan gesekan sabuk).")
    if ss.get("kurva") is not None and ss.get("T_avg") is not None:
        kv = ss.kurva
        posisi = "di bawah" if ss.T_avg < kv["T_opt"] else "di atas"
        poin.append(f"Kurva uji beban menunjukkan η maksimum **{100 * kv['eta_opt']:.1f} %** pada T ≈ "
                    f"**{kv['T_opt']:.3f} N·m**. Torsi rata-rata konveyor **{ss.T_avg:.3f} N·m** ({posisi} titik optimum), "
                    f"η di titik itu ≈ **{100 * ss.eta_avg:.1f} %**. "
                    + ("Motor bekerja dekat titik optimumnya, ukuran motor sudah sesuai."
                       if abs(ss.T_avg - kv["T_opt"]) < 0.25 * kv["T_opt"] else
                       "Motor tidak bekerja dekat titik optimum; pertimbangkan rasio gearbox atau ukuran motor lain."))
    m = d.P_in_W > 0.05 * d.P_in_W.max()
    poin.append(f"Efisiensi sesaat berkisar {100 * np.nanpercentile(d.eta_inst[m], 5):.0f}–"
                f"{100 * np.nanpercentile(d.eta_inst[m], 95):.0f} % (persentil 5–95). Efisiensi rendah saat start "
                "dan beban ringan karena rugi gesek tetap mendominasi; lonjakan sesaat terjadi ketika kotak masuk "
                "dan energi kinetik beban ikut terhitung sebagai daya poros.")
    return poin


def hal_interpretasi():
    ss = st.session_state
    st.header("Engineering Interpretation")
    h = hasil_terkini()
    if ss.get("kurva") is not None and ss.get("T_avg") is None:
        d = h.df
        ss.T_avg = float(np.mean(d.torque_Nm[d.P_in_W > 0.05 * d.P_in_W.max()]))
        ss.eta_avg = float(ip.interpolasi(ss.metode_kurva, ss.kurva["T"], ss.kurva["eta"], np.array([ss.T_avg]))[0])
    for p in teks_interpretasi(ss, h):
        st.markdown(f"- {p}")

    if h.E_cu is not None:
        lain = max(h.E_lain, 0)
        f = go.Figure(go.Bar(x=[h.E_out, h.E_cu, lain], y=["Kerja poros", "Rugi tembaga", "Rugi gesek & lain"],
                             orientation="h", marker_color=[C["biru"], C["oranye"], C["aqua"]],
                             text=[f"{v:,.0f} J ({100 * v / h.E_in:.0f}%)" for v in (h.E_out, h.E_cu, lain)],
                             textposition="outside"))
        f.update_layout(hovermode="closest")
        f.update_xaxes(range=[0, 1.25 * h.E_in])
        st.plotly_chart(gaya(f, "Ke mana energi listrik pergi", "Energi [J]", None, 280), width="stretch")

    st.subheader("Rekomendasi")
    st.markdown("""
- **Soft start** yang lebih panjang menekan arus puncak sehingga rugi tembaga saat start berkurang.
- Hindari operasi lama pada beban sangat ringan (η turun karena rugi gesek tetap).
- Untuk beban berat yang sering, pertimbangkan motor dengan R jangkar lebih kecil atau rasio gearbox lebih besar
  agar titik operasi bergeser ke daerah η maksimum.
""")
    st.subheader("Keterbatasan model")
    st.markdown("""
- Data adalah **simulasi**: model motor DC linier (tanpa saturasi, suhu konstan, R tidak berubah karena panas).
- Rugi inti dimodelkan sebagai gesekan Coulomb setara; rugi gearbox (η_g = 90 %) tidak masuk efisiensi motor.
- Gesek sabuk diasumsikan gesek gelinding konstan, gearbox self-locking (sabuk tidak mundur saat berhenti).
- Interpolasi pada data dengan perubahan mendadak (kotak masuk) memiliki residual terbesar di titik lonjakan.
- **Potensi praktikum:** ganti CSV simulasi dengan log Arduino/DAQ (sensor INA219 untuk V-I, encoder untuk
  kecepatan, load cell/torque sensor untuk torsi) tanpa mengubah kode dashboard.
""")


# ---------------------------------------------------------------------------
# 7. REPORT
# ---------------------------------------------------------------------------
def buat_ringkasan(ss, h):
    r = {"tanggal": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "file_data": ss.nama_file,
         "label_sumber": ss.label, "metode_integrasi": h.metode_int, "metode_interpolasi": h.metode_interp,
         "E_in_J": h.E_in, "E_out_J": h.E_out, "eta_siklus": h.eta,
         "E_cu_J": h.E_cu, "E_gesek_lain_J": h.E_lain, "E_angkat_barang_J": h.E_angkat}
    if ss.get("ref"):
        r.update(E_in_ref_J=ss.ref["E_in_J"], E_out_ref_J=ss.ref["E_out_J"], eta_ref=ss.ref["eta_total"],
                 error_rel_E_in_pct=100 * (h.E_in - ss.ref["E_in_J"]) / ss.ref["E_in_J"],
                 error_rel_E_out_pct=100 * (h.E_out - ss.ref["E_out_J"]) / ss.ref["E_out_J"])
    if ss.get("kurva") is not None:
        r.update(T_eta_maks_Nm=ss.kurva["T_opt"], eta_maks=ss.kurva["eta_opt"], metode_kurva=ss.metode_kurva)
    return r


def laporan_html(ss, h, ringkas):
    d = h.df
    f1 = go.Figure()
    f1.add_scatter(x=d.t_s, y=d.P_in_W, name="P_in", line=dict(color=C["biru"], width=2))
    f1.add_scatter(x=d.t_s, y=d.P_out_W, name="P_out", line=dict(color=C["oranye"], width=2))
    gaya(f1, "Daya masuk dan keluar", "t [s]", "Daya [W]")
    f2 = go.Figure(go.Scatter(x=d.t_s, y=100 * d.eta_inst, line=dict(color=C["magenta"], width=2)))
    gaya(f2, "Efisiensi sesaat", "t [s]", "η [%]")
    tabel = "".join(f"<tr><td>{k}</td><td>{v:.6g}</td></tr>" if isinstance(v, float)
                    else f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in ringkas.items())
    poin = "".join(f"<li>{p.replace('**', '')}</li>" for p in teks_interpretasi(ss, h))
    return f"""<!doctype html><html lang="id"><head><meta charset="utf-8">
<title>Laporan MotorEfficiency</title>
<style>body{{font-family:system-ui,sans-serif;max-width:960px;margin:24px auto;padding:0 16px;color:#222}}
table{{border-collapse:collapse}}td{{border:1px solid #ccc;padding:4px 10px}}h1{{margin-bottom:0}}</style></head>
<body><h1>Laporan Analisis Efisiensi Motor Konveyor</h1>
<p>MotorEfficiency Dashboard · RPL-18 · dibuat {ringkas['tanggal']}<br>
<b>Sumber data: {ss.label}</b> ({ss.nama_file})</p>
<h2>Ringkasan numerik</h2><table>{tabel}</table>
<h2>Interpretasi teknik</h2><ul>{poin}</ul>
<h2>Grafik</h2>{f1.to_html(full_html=False, include_plotlyjs="cdn")}{f2.to_html(full_html=False, include_plotlyjs=False)}
<p style="color:#666">Integrasi dan interpolasi dihitung dengan implementasi sendiri (modul numerik/).</p>
</body></html>"""


def hal_report():
    ss = st.session_state
    st.header("Report")
    h = hasil_terkini()
    if ss.get("kurva") is not None and ss.get("T_avg") is None:
        d = h.df
        ss.T_avg = float(np.mean(d.torque_Nm[d.P_in_W > 0.05 * d.P_in_W.max()]))
        ss.eta_avg = float(ip.interpolasi(ss.metode_kurva, ss.kurva["T"], ss.kurva["eta"], np.array([ss.T_avg]))[0])
    r = buat_ringkasan(ss, h)
    st.dataframe(pd.DataFrame({"besaran": list(r.keys()), "nilai": [str(v) for v in r.values()]}),
                 width="stretch", hide_index=True)
    c = st.columns(4)
    c[0].download_button("⬇ Hasil time-series (CSV)", h.df.to_csv(index=False).encode(),
                         "hasil_analisis_timeseries.csv", "text/csv")
    c[1].download_button("⬇ Ringkasan (CSV)", pd.DataFrame([r]).to_csv(index=False).encode(),
                         "ringkasan_efisiensi.csv", "text/csv")
    c[2].download_button("⬇ Ringkasan (JSON)", json.dumps(r, indent=2, default=float).encode(),
                         "ringkasan_efisiensi.json", "application/json")
    c[3].download_button("⬇ Laporan (HTML)", laporan_html(ss, h, r).encode(),
                         "laporan_motor_efficiency.html", "text/html")
    st.caption("Laporan HTML bisa dibuka di browser lalu dicetak ke PDF (Ctrl+P).")


{"Overview": hal_overview, "Data Management": hal_data, "Numerical Computation": hal_komputasi,
 "Visualization": hal_visual, "Evaluation": hal_evaluasi,
 "Engineering Interpretation": hal_interpretasi, "Report": hal_report}[menu]()
