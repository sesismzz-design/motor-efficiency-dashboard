function tulis_csv(nama_file, header, M, komentar)
% TULIS_CSV  Menulis matriks numerik M ke CSV dengan baris header.
%   Ditulis manual dengan fprintf agar kompatibel MATLAB & GNU Octave.
%   komentar (opsional): baris metadata diawali '#', dibaca Python dengan
%   pandas.read_csv(..., comment='#').
fid = fopen(nama_file, 'w');
if fid < 0, error('Tidak bisa membuka %s', nama_file); end
if nargin >= 4
    for k = 1:numel(komentar)
        fprintf(fid, '# %s\n', komentar{k});
    end
end
fprintf(fid, '%s', header{1});
fprintf(fid, ',%s', header{2:end});
fprintf(fid, '\n');
fmt = [repmat('%.8g,', 1, size(M,2)-1) '%.8g\n'];
fprintf(fid, fmt, M.');
fclose(fid);
end
