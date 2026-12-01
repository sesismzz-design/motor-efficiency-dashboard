function S = simulasi_rk4(p)
% SIMULASI_RK4  Simulasi motor DC + konveyor dengan Runge-Kutta orde 4
%   (ditulis manual, tanpa ode45) pada langkah halus p.dt.
%
%   Output S berisi:
%     S.t, S.V, S.I, S.w, S.xb, S.T_shaft, S.T_L, S.m_load  -> data tersampling (p.Ts)
%     S.ref  -> energi referensi dihitung pada grid halus (dt = p.dt)
%     S.x_entry -> posisi sabuk saat tiap kotak masuk (untuk animasi)

n  = round(p.t_end/p.dt);
dt = p.dt;
nb = numel(p.t_box);
x_entry = nan(1, nb);       % posisi sabuk ketika kotak k diletakkan
x  = [0; 0; 0];             % [i; w; xb] awal

% Prealokasi data halus (dipakai untuk referensi energi)
tf  = (0:n)'*dt;
Vf  = zeros(n+1,1); If = Vf; wf = Vf; xbf = Vf; Tsf = Vf; TLf = Vf; mf = Vf;
Pf_fric = Vf;

for k = 1:n+1
    t = tf(k);
    % ---- update kotak yang masuk / keluar sabuk ----
    for j = 1:nb
        if isnan(x_entry(j)) && t >= p.t_box(j)
            x_entry(j) = x(3);
        end
    end
    on_belt = ~isnan(x_entry) & (x(3) - x_entry) < p.L_belt;
    m_load  = sum(p.m_box(on_belt));

    V = profil_tegangan(t, p);
    [~, info] = model_motor(t, x, V, m_load, p);

    % ---- simpan ----
    Vf(k) = V; If(k) = x(1); wf(k) = x(2); xbf(k) = x(3);
    Tsf(k) = info.T_shaft; TLf(k) = info.T_L; mf(k) = m_load;
    Pf_fric(k) = (p.b*x(2) + p.Tc*tanh(x(2)/p.w_s))*x(2);

    if k == n+1, break; end

    % ---- satu langkah RK4 (massa beban konstan dalam satu langkah) ----
    V2 = profil_tegangan(t + dt/2, p);
    V3 = profil_tegangan(t + dt,   p);
    k1 = model_motor(t,        x,            V,  m_load, p);
    k2 = model_motor(t + dt/2, x + dt/2*k1,  V2, m_load, p);
    k3 = model_motor(t + dt/2, x + dt/2*k2,  V2, m_load, p);
    k4 = model_motor(t + dt,   x + dt*k3,    V3, m_load, p);
    x  = x + dt/6*(k1 + 2*k2 + 2*k3 + k4);
end

% ---------------- Referensi energi (grid halus) ----------------
Pin  = Vf.*If;
Pout = Tsf.*wf;
Pcu  = p.R*If.^2;
S.ref.E_in   = trapz_manual(tf, Pin);
S.ref.E_out  = trapz_manual(tf, Pout);
S.ref.E_cu   = trapz_manual(tf, Pcu);
S.ref.E_fric = trapz_manual(tf, Pf_fric);
S.ref.dE_L   = 0.5*p.L*(If(end)^2 - If(1)^2);
S.ref.dE_rot = 0.5*p.Jm*(wf(end)^2 - wf(1)^2);
S.ref.eta    = S.ref.E_out/S.ref.E_in;
S.ref.residual_neraca = S.ref.E_in - (S.ref.E_out + S.ref.E_cu + S.ref.E_fric ...
                         + S.ref.dE_L + S.ref.dE_rot);
S.ref.dt = dt;

% ---------------- Downsampling ke periode sampling Ts ----------------
step = round(p.Ts/dt);
idx  = 1:step:n+1;
S.t = tf(idx); S.V = Vf(idx); S.I = If(idx); S.w = wf(idx); S.xb = xbf(idx);
S.T_shaft = Tsf(idx); S.T_L = TLf(idx); S.m_load = mf(idx);
S.v_belt = S.w*p.r/p.N;
S.x_entry = x_entry;
end

function I = trapz_manual(x, y)
% Trapesium komposit (grid halus) untuk nilai referensi.
I = sum((x(2:end) - x(1:end-1)).*(y(2:end) + y(1:end-1))/2);
end
