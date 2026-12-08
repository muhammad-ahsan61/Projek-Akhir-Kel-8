"""Konfigurasi simulasi lift (semua angka yang bisa diubah ada di sini)."""

CONFIG = {
    "floors": 7,
    "max_fill": 0.90,     # maks. porsi luas lantai lift yang boleh ditempati orang (bisa diubah)
    "elev_w": 1.5,        # lebar dalam lift  (meter)
    "elev_d": 1.5,        # kedalaman dalam lift (meter)
    "cell": 0.25,         # ukuran satu kotak papan catur (meter)
    "floor_time": 1.0,    # detik untuk menempuh satu lantai (kecepatan 1x)
    "open_time": 0.6,     # waktu pintu membuka
    "close_time": 0.6,    # waktu pintu menutup
    "step_time": 0.45,    # waktu per orang naik / turun
    "spawn_min": 2.0,     # panggilan baru muncul tiap spawn_min..spawn_max detik
    "spawn_max": 10.0,
    "group_min": 1,       # jumlah orang per panggilan
    "group_max": 5,
    "camera_fps": 15,     # berapa kali per detik kamera lift mengambil gambar dan menghitung orang
}

NAMES = ["A", "B"]                 # nama kedua lift
MIN_AREA = 0.28 * 0.18             # luas alas orang terkecil (m^2)
