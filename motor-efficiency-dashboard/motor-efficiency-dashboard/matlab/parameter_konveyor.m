function p = parameter_konveyor()
% PARAMETER_KONVEYOR  Parameter motor DC magnet permanen + konveyor sabuk.
%   Semua satuan SI. Nilai mewakili motor DC 24 V kelas ~100 W yang
%   memutar konveyor sabuk miring lewat gearbox. Nilai ini ASUMSI desain
%   (bukan hasil ukur), silakan ganti dengan datasheet motor yang dipakai.

% ---------------- Motor DC ----------------
p.V_rated = 24;        % tegangan nominal [V]
p.R       = 1.8;       % resistansi jangkar [ohm]
p.L       = 3.5e-3;    % induktansi jangkar [H]
p.Kt      = 0.065;     % konstanta torsi [N.m/A]
p.Ke      = 0.065;     % konstanta GGL balik [V.s/rad]  (SI: Ke = Kt)
p.Jm      = 1.6e-4;    % inersia rotor [kg.m^2]
p.b       = 4.0e-5;    % gesekan viskos rotor [N.m.s/rad]
p.Tc      = 0.012;     % gesekan Coulomb / rugi inti setara [N.m]

% ---------------- Transmisi & konveyor ----------------
p.N       = 20;        % rasio gearbox (motor : roller)
p.eta_g   = 0.90;      % efisiensi gearbox
p.r       = 0.05;      % jari-jari roller penggerak [m]
p.L_belt  = 4.0;       % panjang lintasan sabuk [m]
p.m_belt  = 10;        % massa sabuk + roller setara [kg]
p.mu      = 0.035;     % koefisien gesek gelinding sabuk
p.theta   = 8*pi/180;  % sudut kemiringan konveyor [rad]
p.g       = 9.81;      % gravitasi [m/s^2]
p.w_s     = 2.0;       % kecepatan penghalus tanh untuk gesekan [rad/s]

% ---------------- Jadwal barang (kotak) ----------------
% Waktu kotak diletakkan di ujung masuk [s] dan massanya [kg]
p.t_box = [1.0 3.0 5.5 7.5 9.0 11.5 14.0 16.0 18.5 20.5 22.0];
p.m_box = [6   12  8   15  10  18   7    14   9    20   11 ];

% ---------------- Simulasi ----------------
p.t_end   = 30;        % durasi simulasi [s]
p.dt      = 1e-4;      % langkah RK4 internal (halus) [s]
p.Ts      = 0.02;      % periode sampling data ekspor (50 Hz) [s]
end
