%% MAIN_KONVEYOR  Simulasi motor DC penggerak konveyor + animasi + ekspor CSV
%  Proyek : MotorEfficiency Dashboard - Sistem Analisis Efisiensi Motor Listrik
%  Bidang : Kontrol & Mekatronika (NRP RPL-18)
%
%  Alur:
%   1) Simulasi motor DC + konveyor (RK4 manual, dt = 0.1 ms)
%   2) Animasi konveyor dan grafik real-time
%   3) Ekspor data "sensor" (50 Hz) ke CSV  --> input dashboard Python
%   4) Ekspor nilai referensi energi (grid halus) untuk validasi
%   5) Uji beban dinamometer (titik kurva efisiensi) untuk interpolasi
%
%  CATATAN KEJUJURAN DATA: semua data dari skrip ini adalah DATA SIMULASI,
%  bukan pengukuran riil. Label "SIMULASI" ikut ditulis di header CSV.
%
%  Cara pakai: buka folder ini di MATLAB lalu jalankan  >> main_konveyor
%  Kompatibel juga dengan GNU Octave >= 6.

clc; close all;

% ---------------- Opsi ----------------
if ~exist('TAMPILKAN_ANIMASI', 'var'), TAMPILKAN_ANIMASI = true;  end
if ~exist('SIMPAN_GIF', 'var'),        SIMPAN_GIF        = false; end
if ~exist('TAMBAH_NOISE', 'var'),      TAMBAH_NOISE      = false; end % noise sensor sintetis
if ~exist('BUKA_DASHBOARD', 'var'),    BUKA_DASHBOARD    = false; end % jalankan streamlit
FOLDER_OUT = fullfile('..', 'dashboard', 'data');
if ~exist(FOLDER_OUT, 'dir'), mkdir(FOLDER_OUT); end

% ---------------- 1) Simulasi ----------------
p = parameter_konveyor();
fprintf('Simulasi %.0f s dengan RK4, dt = %.1e s ...\n', p.t_end, p.dt);
tic; S = simulasi_rk4(p); fprintf('Selesai dalam %.1f s\n', toc);

rpm  = S.w*60/(2*pi);
V_m = S.V; I_m = S.I; w_m = S.w; T_m = S.T_shaft;
if TAMBAH_NOISE
    randn('seed', 18);                         % reproducible
    V_m = V_m + 0.05*randn(size(V_m));         % ripple tegangan  sigma 50 mV
    I_m = I_m + 0.03*randn(size(I_m));         % sensor arus      sigma 30 mA
    w_m = w_m + 0.50*randn(size(w_m));         % encoder          sigma 0.5 rad/s
    T_m = T_m + 0.003*randn(size(T_m));        % sensor torsi     sigma 3 mN.m
end

% ---------------- 3) Ekspor data time-series ----------------
hdr = {'t_s','V_volt','I_amp','omega_rad_s','rpm','torque_Nm', ...
       'v_belt_m_s','load_kg','belt_pos_m'};
M = [S.t, V_m, I_m, w_m, w_m*60/(2*pi), T_m, S.v_belt, S.m_load, S.xb];
info = {'SUMBER: DATA SIMULASI MATLAB (main_konveyor.m), BUKAN PENGUKURAN RIIL', ...
        sprintf('Model: motor DC magnet permanen + konveyor sabuk miring %.0f deg, RK4 dt=%.0e s, sampling Ts=%.3f s', ...
                p.theta*180/pi, p.dt, p.Ts), ...
        sprintf('Noise sensor sintetis: %d (1=ya)', TAMBAH_NOISE), ...
        'torque_Nm = torsi poros motor (sensor torsi inline motor-gearbox)'};
f_data = fullfile(FOLDER_OUT, 'data_konveyor.csv');
tulis_csv(f_data, hdr, M, info);

% ---------------- 4) Ekspor referensi energi ----------------
R = S.ref;
hdr_r = {'E_in_J','E_out_J','E_cu_J','E_fric_J','dE_L_J','dE_rot_J', ...
         'eta_total','residual_neraca_J','dt_ref_s'};
tulis_csv(fullfile(FOLDER_OUT, 'referensi_energi.csv'), hdr_r, ...
    [R.E_in R.E_out R.E_cu R.E_fric R.dE_L R.dE_rot R.eta R.residual_neraca R.dt], ...
    {'Referensi: integrasi trapesium pada grid halus RK4 (dt=1e-4 s), dipakai sebagai pembanding'});

% Parameter motor (untuk rumus analitik di dashboard)
hdr_p = {'V_rated','R','L','Kt','Ke','Jm','b','Tc','N','eta_g','r','theta_rad'};
tulis_csv(fullfile(FOLDER_OUT, 'parameter_motor.csv'), hdr_p, ...
    [p.V_rated p.R p.L p.Kt p.Ke p.Jm p.b p.Tc p.N p.eta_g p.r p.theta]);

% ---------------- 5) Uji beban (kurva efisiensi) ----------------
T_list = [0.02 0.05 0.10 0.15 0.20 0.30 0.40 0.55 0.70];   % 9 titik, sengaja jarang
U = uji_beban(p, T_list, p.V_rated);
tulis_csv(fullfile(FOLDER_OUT, 'data_uji_beban.csv'), ...
    {'torque_Nm','V_volt','I_amp','omega_rad_s','rpm','P_in_W','P_out_W'}, U, ...
    {'SUMBER: DATA SIMULASI uji dinamometer (steady state, RK4) pada V = 24 V'});

% ---------------- Ringkasan di Command Window ----------------
fprintf('\n===== RINGKASAN REFERENSI (grid halus) =====\n');
fprintf('Energi listrik masuk  E_in  = %10.2f J\n', R.E_in);
fprintf('Energi mekanik keluar E_out = %10.2f J\n', R.E_out);
fprintf('Rugi tembaga          E_cu  = %10.2f J\n', R.E_cu);
fprintf('Rugi gesek            E_fr  = %10.2f J\n', R.E_fric);
fprintf('Efisiensi rata-rata   eta   = %10.2f %%\n', 100*R.eta);
fprintf('Residual neraca energi      = %10.2e J\n', R.residual_neraca);
fprintf('Data tersimpan di: %s\n', f_data);

% ---------------- 2) Animasi ----------------
if TAMPILKAN_ANIMASI
    animasi_konveyor(S, p, SIMPAN_GIF, 'animasi_konveyor.gif');
end

% ---------------- Opsional: buka dashboard Python ----------------
if BUKA_DASHBOARD
    % membutuhkan Python + streamlit terpasang di PATH
    system('cd ../dashboard && streamlit run app.py &');
end
