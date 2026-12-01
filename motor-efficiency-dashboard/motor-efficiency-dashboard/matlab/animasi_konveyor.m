function animasi_konveyor(S, p, simpan_gif, nama_gif)
% ANIMASI_KONVEYOR  Animasi konveyor sabuk miring + grafik real-time
%   (kecepatan, arus, daya, efisiensi sesaat) dari hasil simulasi S.
if nargin < 3, simpan_gif = false; end
if nargin < 4, nama_gif = 'animasi_konveyor.gif'; end

th = p.theta; Lb = p.L_belt; r = 0.12;          % r gambar (bukan skala fisik)
R2 = [cos(th) -sin(th); sin(th) cos(th)];       % rotasi kemiringan
rot = @(P) R2*P;

fig = figure('Name', 'Simulasi Motor Konveyor', 'Color', 'w', ...
             'Position', [80 60 1100 720]);

% ---------------- Panel konveyor ----------------
ax1 = axes('Parent', fig, 'Position', [0.04 0.61 0.92 0.33]); hold(ax1, 'on'); axis(ax1, 'equal'); axis(ax1, 'off');
title(ax1, 'Konveyor sabuk (motor DC 24 V + gearbox 20:1)');
% rangka & sabuk
P = rot([0 Lb Lb 0; r r -r -r]);
patch(ax1, P(1,:), P(2,:), [0.25 0.25 0.28], 'EdgeColor', 'k');
P = rot([0 Lb Lb 0; -r-0.02 -r-0.02 -r-0.25 -r-0.25]);
patch(ax1, P(1,:), P(2,:), [0.8 0.8 0.82], 'EdgeColor', 'none');
% roller (lingkaran) + jari-jari yang berputar
a = linspace(0, 2*pi, 40);
c0 = rot([0; 0]); c1 = rot([Lb; 0]);
patch(ax1, c0(1)+r*cos(a), c0(2)+r*sin(a), [0.6 0.6 0.65]);
patch(ax1, c1(1)+r*cos(a), c1(2)+r*sin(a), [0.6 0.6 0.65]);
hs0 = plot(ax1, [0 0], [0 0], 'k-', 'LineWidth', 2);
hs1 = plot(ax1, [0 0], [0 0], 'k-', 'LineWidth', 2);
% motor (kotak di roller penggerak ujung atas)
Pm = c1 + [-0.25; -0.62];
rectangle('Parent', ax1, 'Position', [Pm(1) Pm(2) 0.45 0.3], 'FaceColor', [0.15 0.4 0.75], ...
          'Curvature', 0.2);
text(Pm(1)+0.04, Pm(2)+0.15, 'MOTOR', 'Parent', ax1, 'FontSize', 8, 'Color', 'w', 'FontWeight', 'bold');
% kotak barang
nb = numel(p.t_box); hb = cell(nb, 1);
ukuran = 0.18 + 0.12*sqrt(p.m_box/10);          % sisi kotak ~ akar massa
for j = 1:nb
    hb{j} = patch(ax1, nan(1,4), nan(1,4), [0.85 0.6 0.3], 'EdgeColor', [0.5 0.3 0.1]);
end
htxt = text(0, Lb*sin(th)+0.6, '', 'Parent', ax1, 'FontSize', 10);
xlim(ax1, [-0.4 Lb*cos(th)+0.7]); ylim(ax1, [-0.6 Lb*sin(th)+0.9]);

% ---------------- Grafik real-time ----------------
rpm = S.w*60/(2*pi);
Pin = S.V.*S.I; Pout = S.T_shaft.*S.w;
eta = nan(size(Pin)); ok = Pin > 5; eta(ok) = 100*Pout(ok)./Pin(ok);

ax2 = axes('Parent', fig, 'Position', [0.07 0.36 0.40 0.20]); hold(ax2,'on'); grid(ax2,'on');
h_rpm = plot(ax2, nan, nan, 'b', 'LineWidth', 1.4);
xlim(ax2, [0 p.t_end]); ylim(ax2, [0 1.1*max(rpm)]);
ylabel(ax2, 'Kecepatan [rpm]'); title(ax2, 'Kecepatan motor');
ax3 = axes('Parent', fig, 'Position', [0.56 0.36 0.40 0.20]); hold(ax3,'on'); grid(ax3,'on');
h_I = plot(ax3, nan, nan, 'r', 'LineWidth', 1.4);
xlim(ax3, [0 p.t_end]); ylim(ax3, [min(0,min(S.I)) 1.1*max(S.I)]);
ylabel(ax3, 'Arus [A]'); title(ax3, 'Arus jangkar');
ax4 = axes('Parent', fig, 'Position', [0.07 0.07 0.40 0.20]); hold(ax4,'on'); grid(ax4,'on');
h_pi = plot(ax4, nan, nan, 'Color', [0.85 0.33 0.1], 'LineWidth', 1.4);
h_po = plot(ax4, nan, nan, 'Color', [0 0.5 0], 'LineWidth', 1.4);
xlim(ax4, [0 p.t_end]); ylim(ax4, [min(0,min(Pout)) 1.1*max(Pin)]);
ylabel(ax4, 'Daya [W]'); xlabel(ax4, 't [s]'); legend(ax4, {'P_{in}','P_{out}'});
title(ax4, 'Daya listrik masuk vs daya mekanik keluar');
ax5 = axes('Parent', fig, 'Position', [0.56 0.07 0.40 0.20]); hold(ax5,'on'); grid(ax5,'on');
h_eta = plot(ax5, nan, nan, 'm', 'LineWidth', 1.4);
xlim(ax5, [0 p.t_end]); ylim(ax5, [0 100]);
ylabel(ax5, '\eta [%]'); xlabel(ax5, 't [s]'); title(ax5, 'Efisiensi sesaat');

% ---------------- Loop animasi ----------------
step = max(1, round(0.1/p.Ts));          % 1 frame tiap 0.1 s waktu simulasi
first = true;
for k = 1:step:numel(S.t)
    t = S.t(k); xb = S.xb(k);
    % rotasi jari-jari roller
    phi = -xb/p.r;
    set(hs0, 'XData', c0(1)+[0 r*cos(phi)], 'YData', c0(2)+[0 r*sin(phi)]);
    set(hs1, 'XData', c1(1)+[0 r*cos(phi)], 'YData', c1(2)+[0 r*sin(phi)]);
    % posisi kotak
    for j = 1:nb
        s_on = xb - S.x_entry(j);              % jarak tempuh kotak di sabuk
        if t >= p.t_box(j) && ~isnan(S.x_entry(j)) && s_on < Lb
            w_ = ukuran(j);
            Q = rot([s_on s_on+w_ s_on+w_ s_on; r r r+w_ r+w_]);
            set(hb{j}, 'XData', Q(1,:), 'YData', Q(2,:));
        else
            set(hb{j}, 'XData', nan(1,4), 'YData', nan(1,4));
        end
    end
    set(htxt, 'String', sprintf(['t = %5.2f s   V = %5.2f V   I = %5.2f A   ' ...
        'n = %6.0f rpm   v_{sabuk} = %4.2f m/s   beban = %4.1f kg'], ...
        t, S.V(k), S.I(k), rpm(k), S.v_belt(k), S.m_load(k)));
    set(h_rpm, 'XData', S.t(1:k), 'YData', rpm(1:k));
    set(h_I,   'XData', S.t(1:k), 'YData', S.I(1:k));
    set(h_pi,  'XData', S.t(1:k), 'YData', Pin(1:k));
    set(h_po,  'XData', S.t(1:k), 'YData', Pout(1:k));
    set(h_eta, 'XData', S.t(1:k), 'YData', eta(1:k));
    drawnow;
    if simpan_gif
        fr = getframe(fig); [im, map] = rgb2ind(frame2im(fr), 128);
        if first
            imwrite(im, map, nama_gif, 'gif', 'LoopCount', Inf, 'DelayTime', 0.1);
            first = false;
        else
            imwrite(im, map, nama_gif, 'gif', 'WriteMode', 'append', 'DelayTime', 0.1);
        end
    end
end
end

