function U = uji_beban(p, T_list, V)
% UJI_BEBAN  Simulasi uji dinamometer: motor diberi tegangan konstan V dan
%   torsi beban konstan T_L di poros, lalu dibiarkan mencapai steady state.
%   Hasilnya titik-titik kurva efisiensi eta(T) yang nanti DIINTERPOLASI
%   di dashboard Python.

if nargin < 3, V = p.V_rated; end
dt = 1e-4; t_end = 0.8; n = round(t_end/dt);
U = zeros(numel(T_list), 7);
for k = 1:numel(T_list)
    TL = T_list(k);
    f = @(x) [ (V - p.R*x(1) - p.Ke*x(2))/p.L ;
               (p.Kt*x(1) - p.b*x(2) - p.Tc*tanh(x(2)/p.w_s) - TL)/p.Jm ];
    x = [0; 0];
    for s = 1:n
        k1 = f(x); k2 = f(x + dt/2*k1); k3 = f(x + dt/2*k2); k4 = f(x + dt*k3);
        x = x + dt/6*(k1 + 2*k2 + 2*k3 + k4);
    end
    I = x(1); w = x(2);
    Pin = V*I; Pout = TL*w;
    U(k,:) = [TL, V, I, w, w*60/(2*pi), Pin, Pout];
end
end
