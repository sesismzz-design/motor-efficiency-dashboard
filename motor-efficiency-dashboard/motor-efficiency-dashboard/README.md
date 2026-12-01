# MotorEfficiency Dashboard
**Sistem Analisis Efisiensi Motor Listrik, studi kasus motor DC penggerak konveyor**
Bidang Kontrol & Mekatronika · NRP RPL-18 · Proyek Metode Numerik

> **Label data (wajib jujur):** semua data contoh di `dashboard/data/` adalah **DATA SIMULASI**
> dari skrip MATLAB `matlab/main_konveyor.m`, bukan hasil pengukuran. Header CSV memuat label ini.

---

## 1. Gambaran sistem

```
 MATLAB / GNU Octave                                  Python (Streamlit)
 ┌───────────────────────────────┐                    ┌──────────────────────────────────┐
 │ main_konveyor.m               │                    │ app.py (7 menu)                  │
 │  • model motor DC + konveyor  │   file CSV         │  • Data Management (upload)      │
 │  • RK4 manual, dt = 0,1 ms    │ ─────────────────▶ │  • Interpolasi (buatan sendiri)  │
 │  • animasi konveyor real-time │  dashboard/data/   │  • Integrasi  (buatan sendiri)   │
 │  • ekspor CSV 50 Hz           │                    │  • Evaluasi error vs referensi   │
 └───────────────────────────────┘                    │  • Laporan CSV / JSON / HTML     │
        ▲ opsional: MATLAB Engine for Python ─────────┴──────────────────────────────────┘
```

Penghubung MATLAB ↔ Python adalah **file CSV** (paling sederhana dan mudah diperiksa).
Opsional, `dashboard/jalankan_matlab_dari_python.py` menjalankan simulasi MATLAB langsung dari Python
memakai *MATLAB Engine API for Python*.

## 2. Struktur folder

```
motor-efficiency-dashboard/
├── README.md
├── docs/preview_animasi_6s.png      cuplikan animasi (6 s pertama, dirender di Octave)
├── matlab/
│   ├── main_konveyor.m              skrip utama: simulasi → ekspor CSV → animasi
│   ├── parameter_konveyor.m         parameter motor, gearbox, konveyor, jadwal kotak
│   ├── profil_tegangan.m            profil V(t): soft start, mode lambat, soft stop
│   ├── model_motor.m                persamaan keadaan motor DC + beban konveyor
│   ├── simulasi_rk4.m               Runge-Kutta 4 manual + referensi energi grid halus
│   ├── uji_beban.m                  uji dinamometer (9 titik kurva efisiensi)
│   ├── animasi_konveyor.m           animasi sabuk, roller, kotak + grafik real-time
│   └── tulis_csv.m                  penulis CSV (kompatibel MATLAB & Octave)
└── dashboard/
    ├── app.py                       dashboard Streamlit
    ├── jalankan_matlab_dari_python.py  (opsional) MATLAB Engine
    ├── requirements.txt
    ├── numerik/
    │   ├── interpolasi.py           linier, Lagrange (global & lokal), spline kubik natural + Thomas
    │   ├── integrasi.py             trapesium, Simpson 1/3 (+3/8 untuk sisa ganjil), kumulatif
    │   ├── analisis.py              daya, energi, efisiensi, rugi, model analitik motor DC
    │   └── validasi.py              konvergensi, uji fungsi analitik, hold-out, leave-one-out
    ├── tests/test_numerik.py        uji otomatis vs NumPy/SciPy
    └── data/                        CSV hasil MATLAB (diisi ulang setiap main_konveyor dijalankan)
```

## 3. Cara menjalankan

### a. Simulasi MATLAB (menghasilkan data)
1. Buka MATLAB, pindah ke folder `matlab/`.
2. Jalankan `main_konveyor`.
3. Simulasi 30 s berjalan (biasanya beberapa detik di MATLAB; sekitar 2 menit di GNU Octave), ringkasan energi tampil di Command Window, lalu
   animasi konveyor muncul. File CSV ditulis ke `../dashboard/data/`.

Opsi (set di Command Window sebelum menjalankan):
```matlab
TAMPILKAN_ANIMASI = false;   % lewati animasi
SIMPAN_GIF = true;           % simpan animasi_konveyor.gif (untuk presentasi)
TAMBAH_NOISE = true;         % tambahkan noise sensor sintetis (uji ketahanan)
BUKA_DASHBOARD = true;       % jalankan streamlit otomatis setelah simulasi
main_konveyor
```
Skrip juga sudah diuji berjalan di **GNU Octave** (`octave --eval main_konveyor`).

### b. Dashboard Python
```bash
cd dashboard
pip install -r requirements.txt
streamlit run app.py
```
Browser akan membuka `http://localhost:8501`. Data contoh langsung termuat.

### c. Uji otomatis algoritma
```bash
cd dashboard
python -m pytest -q        # 8 uji: trapesium vs numpy, orde konvergensi, spline vs scipy, Thomas vs linalg
```

## 4. Model matematika

**Motor DC magnet permanen**
```
L di/dt   = V − R·i − Ke·ω
J_eq dω/dt = Kt·i − b·ω − Tc·tanh(ω/ωs) − T_L
```
**Beban konveyor** (sabuk miring θ = 8°, gearbox N = 20, roller r = 5 cm):
```
F   = μ (m_sabuk + m_barang) g cosθ + m_barang g sinθ
T_L = F·r / (N·η_g)
```
**Besaran yang dianalisis**
```
P_in  = V·I            P_out = T_poros·ω          η(t) = P_out / P_in
E_in  = ∫ P_in dt      E_out = ∫ P_out dt         η_siklus = E_out / E_in
E_cu  = ∫ R·I² dt      (rugi tembaga)
```
**Steady state (pembanding analitik kurva efisiensi)**
```
ω = (V − R(T+Tc)/Kt) / (Ke + R·b/Kt)     I = (T + Tc + b·ω)/Kt     η = T·ω / (V·I)
```

| Parameter | Nilai | Parameter | Nilai |
|---|---|---|---|
| V nominal | 24 V | N gearbox | 20 |
| R | 1,8 Ω | η gearbox | 0,90 |
| L | 3,5 mH | r roller | 0,05 m |
| Kt = Ke | 0,065 N·m/A | panjang sabuk | 4 m |
| Jm | 1,6·10⁻⁴ kg·m² | massa sabuk | 10 kg |
| b | 4·10⁻⁵ N·m·s/rad | μ gelinding | 0,035 |
| Tc | 0,012 N·m | kemiringan | 8° |

Nilai ini adalah **asumsi desain**. Ganti di `parameter_konveyor.m` sesuai datasheet motor yang dipakai.

## 5. Metode numerik dan alasannya

| Kebutuhan | Metode | Alasan |
|---|---|---|
| Energi = ∫P dt dari data sampling | **Trapesium komposit** | bekerja pada grid tidak seragam, orde 2, robust untuk sinyal berlonjak |
| | **Simpson 1/3 komposit** (+3/8 untuk interval ganjil) | orde 4 pada sinyal mulus; butuh grid seragam |
| Data hilang / tidak seragam → grid seragam | **Interpolasi linier, Lagrange lokal orde 2/3, spline kubik natural** | Simpson mensyaratkan grid seragam |
| Kurva η(T) dari 9 titik uji beban | **Spline kubik natural / Lagrange lokal** | mencari η maksimum dan η pada torsi kerja konveyor |
| Pembanding | **Lagrange global derajat 8** | memperlihatkan osilasi Runge |
| Sistem tridiagonal spline | **Algoritma Thomas** | O(n), ditulis sendiri |

Semua algoritma inti ada di `dashboard/numerik/` dan **tidak** memanggil `numpy.trapz`, `scipy.integrate`,
atau `scipy.interpolate`. Pustaka hanya dipakai sebagai **cek silang** di menu Evaluation dan di `tests/`.

## 6. Menu dashboard

| Menu | Isi |
|---|---|
| **Overview** | perumusan masalah, variabel, batas operasi, alur MATLAB→Python, KPI energi & η |
| **Data Management** | upload CSV (data utama + referensi + parameter + uji beban), label sumber data, pemetaan kolom, satuan rpm/rad/s, resampling, skenario "hapus acak x% sampel", statistik & NaN |
| **Numerical Computation** | pilih metode integrasi/interpolasi, E_in, E_out, η, rugi tembaga, tabel jejak segmen Simpson/trapesium, basis Lagrange pada t tertentu, koefisien spline, η maksimum dari kurva |
| **Visualization** | V, I, rpm, torsi, daya masuk/keluar/rugi, energi kumulatif, η sesaat, peta efisiensi (kurva η(T) + titik operasi) |
| **Evaluation** | error vs referensi MATLAB & numpy, konvergensi log-log + orde empiris, uji fungsi analitik, residual hold-out interpolasi, error interpolasi vs rumus analitik + leave-one-out, neraca energi |
| **Engineering Interpretation** | narasi otomatis (ke mana energi pergi, posisi titik kerja vs η maksimum), rekomendasi, keterbatasan model, potensi praktikum |
| **Report** | unduh hasil time-series (CSV), ringkasan (CSV/JSON), laporan HTML (bisa dicetak ke PDF) |

## 7. Hasil dengan data contoh (simulasi)

| Besaran | Dashboard (Simpson 1/3, Δt = 20 ms) | Referensi MATLAB (dt = 0,1 ms) | Error relatif |
|---|---|---|---|
| E_in | 1567,46 J | 1567,47 J | −0,0009 % |
| E_out | 1033,22 J | 1032,46 J | +0,07 % |
| η siklus | 65,92 % | 65,87 % | +0,05 poin |

- Rugi tembaga sekitar 373 J (70 % dari total rugi), rugi gesek sekitar 161 J. Residual neraca energi MATLAB −2,9·10⁻⁴ J.
- η maksimum (spline pada 9 titik uji) sekitar **69 % pada T ≈ 0,136 N·m**. Torsi rata-rata konveyor sekitar 0,150 N·m,
  jadi motor bekerja dekat titik optimum.
- Skenario 30 % sampel dihapus lalu diinterpolasi spline: E_in = 1567,51 J (error 0,002 %).
- Fungsi uji sin x pada [0, π]: rasio error saat h dibagi dua sekitar 4 (trapesium) dan sekitar 16 (Simpson), sesuai orde 2 dan 4.
- Pada data konveyor, Simpson **tidak** lebih akurat dari trapesium karena P(t) berlonjak saat kotak masuk
  (fungsi tidak mulus). Ini temuan yang layak dibahas di laporan.

## 8. Format CSV untuk data riil

Kolom minimal (nama bebas, dipetakan di menu Data Management):
```
t_s, V_volt, I_amp, omega_rad_s (atau rpm), torque_Nm
```
Baris diawali `#` dibaca sebagai metadata. Contoh sumber riil untuk praktikum: INA219/ACS712 (V, I),
encoder/optocoupler (kecepatan), sensor torsi atau load cell dengan lengan (torsi), dicatat lewat Arduino/DAQ.

## 9. Keterbatasan
- Model motor linier: tanpa saturasi magnetik, R konstan (efek suhu diabaikan).
- Rugi inti didekati sebagai gesekan Coulomb setara; efisiensi gearbox tidak masuk efisiensi motor.
- Gearbox diasumsikan *self-locking* sehingga sabuk tidak mundur saat berhenti.
- Data adalah simulasi. Untuk penilaian "kualitas data", sebutkan ini secara eksplisit di laporan.
