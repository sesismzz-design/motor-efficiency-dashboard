"""
OPSIONAL: menjalankan simulasi MATLAB langsung dari Python lewat
MATLAB Engine API for Python, lalu CSV hasilnya otomatis dipakai dashboard.

Instalasi engine (sekali saja, versi harus cocok dengan MATLAB Anda):
    pip install matlabengine
Cara pakai:
    python jalankan_matlab_dari_python.py            # tanpa animasi
    python jalankan_matlab_dari_python.py --animasi  # dengan animasi konveyor

Jika engine tidak tersedia, cukup jalankan main_konveyor.m di MATLAB:
file CSV akan ditulis ke dashboard/data/ (penghubung MATLAB <-> Python).
"""
import os
import sys

FOLDER_MATLAB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "matlab")

try:
    import matlab.engine
except ImportError:
    sys.exit("matlab.engine belum terpasang. Jalankan main_konveyor.m langsung di MATLAB.")

animasi = "--animasi" in sys.argv
print("Menyalakan MATLAB Engine ...")
eng = matlab.engine.start_matlab()
eng.cd(os.path.abspath(FOLDER_MATLAB), nargout=0)
eng.workspace["TAMPILKAN_ANIMASI"] = animasi
eng.eval("main_konveyor", nargout=0)
if animasi:
    input("Animasi selesai. Tekan Enter untuk menutup MATLAB ...")
eng.quit()
print("Selesai. Jalankan:  streamlit run app.py")
