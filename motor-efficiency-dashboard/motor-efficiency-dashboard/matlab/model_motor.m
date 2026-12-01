function [dx, info] = model_motor(t, x, V, m_load, p)
% MODEL_MOTOR  Persamaan keadaan motor DC + konveyor.
%   x = [i; w; xb]   i  = arus jangkar [A]
%                    w  = kecepatan sudut motor [rad/s]
%                    xb = posisi sabuk [m]
%
%   Listrik : L di/dt = V - R i - Ke w
%   Mekanik : J_eq dw/dt = Kt i - b w - Tc*tanh(w/w_s) - T_L
%   Sabuk   : dxb/dt = w r / N
%
%   T_L = torsi beban konveyor dilihat dari poros motor:
%   F   = mu (m_belt+m_load) g cos(theta) + m_load g sin(theta)
%   T_L = F r / (N eta_g)
%   tanh(w/w_s) dipakai agar gaya gesek/beban halus di sekitar w = 0
%   (asumsi: gearbox self-locking sehingga sabuk tidak berbalik arah).

i = x(1); w = x(2);
sgn  = tanh(w/p.w_s);
F    = p.mu*(p.m_belt + m_load)*p.g*cos(p.theta) + m_load*p.g*sin(p.theta);
T_L  = F*p.r/(p.N*p.eta_g)*sgn;
J_L  = (p.m_belt + m_load)*p.r^2/(p.N^2*p.eta_g);  % inersia beban di poros motor
Jeq  = p.Jm + J_L;
T_e  = p.Kt*i;                                     % torsi elektromagnetik
T_f  = p.b*w + p.Tc*sgn;                           % rugi gesek di motor

di = (V - p.R*i - p.Ke*w)/p.L;
dw = (T_e - T_f - T_L)/Jeq;
dxb = w*p.r/p.N;
dx = [di; dw; dxb];

% Torsi poros (yang terbaca sensor torsi inline motor-gearbox):
% T_shaft = T_e - T_f - Jm*dw/dt  = T_L + J_L*dw/dt
info.T_e     = T_e;
info.T_L     = T_L;
info.T_shaft = T_e - T_f - p.Jm*dw;
info.Jeq     = Jeq;
end
