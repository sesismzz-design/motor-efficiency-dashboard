function V = profil_tegangan(t, p)
% PROFIL_TEGANGAN  Tegangan suplai motor sebagai fungsi waktu.
%   0-2 s    : soft start (ramp 0 -> 24 V)
%   2-13 s   : kecepatan penuh 24 V
%   13-14 s  : turun ke 18 V (mode kecepatan rendah)
%   14-19 s  : 18 V
%   19-20 s  : naik lagi ke 24 V
%   20-26 s  : 24 V
%   26-28 s  : soft stop (ramp 24 -> 0 V)
%   28-30 s  : berhenti
Vr = p.V_rated; Vl = 0.75*Vr;
if t < 2
    V = Vr*t/2;
elseif t < 13
    V = Vr;
elseif t < 14
    V = Vr + (Vl-Vr)*(t-13);
elseif t < 19
    V = Vl;
elseif t < 20
    V = Vl + (Vr-Vl)*(t-19);
elseif t < 26
    V = Vr;
elseif t < 28
    V = Vr*(28-t)/2;
else
    V = 0;
end
end
