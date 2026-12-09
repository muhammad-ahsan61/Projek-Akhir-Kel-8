# Lift Pintar: Mendeteksi Lift Penuh dan Melewati Panggilan

Simulasi dua lift dan tujuh lantai dengan antarmuka desktop (Tkinter). Lift mendeteksi apakah dirinya sudah penuh, dengan menghitung orang di dalamnya dari gambar kamera virtual. Saat penuh, lift melewati panggilan dari lantai lain dan hanya berhenti untuk menurunkan penumpang, sampai ada yang turun dan ruang kembali tersedia.

## Persyaratan

- Python 3.8 atau lebih baru
- Tkinter (sudah termasuk di Python untuk Windows dan macOS; di Linux: `sudo apt install python3-tk`)
- Pillow (`pip install -r requirements.txt`)

## Instalasi

```bash
git clone <url-repo>
cd <nama-repo>
pip install -r requirements.txt
```

## Menjalankan

```bash
python3 main.py
```

Di Windows gunakan `python main.py` atau `py main.py`.

Opsi:

| Opsi | Keterangan | Default |
|---|---|---|
| `--max-fill` | Batas isi lift sebagai porsi luas lantai (0–1) | `0.9` |

Contoh:

```bash
python3 main.py --max-fill 0.7
```

Setelah jendela terbuka, tekan **Run** untuk memulai, **Pause** untuk menjeda, dan **Reset** untuk mengulang.

## Menjalankan Tes

```bash
python3 -m unittest discover -s tests -v
```

`tests/test_gui_helpers.py` dilewati otomatis bila Tkinter tidak terpasang.

## Struktur Kode

```
.
├── main.py              # titik masuk program
├── config.py            # pengaturan (CONFIG), nama lift, konstanta
├── models.py            # kelas Person dan Elevator
├── packing.py           # penataan orang di dalam lift
├── simulation.py        # logika simulasi lift
├── vision.py            # kamera virtual dan penghitungan orang dari gambar
├── gui.py               # tampilan Tkinter
├── requirements.txt     # dependensi (Pillow)
└── tests/
    ├── test_packing.py
    ├── test_simulation.py
    ├── test_vision.py
    └── test_gui_helpers.py
```

| File | Isi utama |
|---|---|
| `main.py` | membaca argumen `--max-fill`, membuat jendela, menjalankan `App` |
| `config.py` | `CONFIG` (jumlah lantai, ukuran lift, waktu, kecepatan panggilan, `camera_fps`), `NAMES`, `MIN_AREA` |
| `models.py` | `Person` (ukuran, lantai asal dan tujuan), `Elevator` (posisi, arah, mode, penumpang) |
| `packing.py` | `pack()` — menata semua orang di dalam lift tanpa tumpang tindih |
| `simulation.py` | `Sim` — panggilan acak, pemilihan lift, gerak lift, pintu, naik dan turun, lift penuh, tambah orang manual |
| `vision.py` | `render_interior()` membuat gambar isi lift, `detect_people()` menghitung orang, `Camera` mengambil gambar secara berkala |
| `gui.py` | `App` — gambar gedung, tampilan kamera tiap lift, tombol kontrol, log |

### Alur ketergantungan

```
config → models → packing → simulation → gui → main
                     vision ──────────────↗
```

`vision` dipakai oleh `gui` dan terhubung ke `simulation` lewat `Sim.counter`.
