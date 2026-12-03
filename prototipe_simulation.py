import time

class Lift:

  def __init__(self, kapasitas_maks=17):
    self.kapasitas_maks = kapasitas_maks
    self.daftar_lantai = ["D", "1", "2", "3", "4", "5", "6", "7"]
    self.posisi_indeks = 0  # Mulai standby di Lantai D
    self.penumpang = []  # Menyimpan indeks lantai tujuan tiap penumpang
    self.antrean_skip = (
        []
    )  # Menyimpan lantai yang tadi di-skip karena lift penuh

  def ke_indeks(self, nama):
    nama_str = str(nama).strip().upper()
    return (
        self.daftar_lantai.index(nama_str)
        if nama_str in self.daftar_lantai
        else None
    )

  def ke_nama(self, indeks):
    return self.daftar_lantai[indeks]

  def apakah_penuh(self):
    return len(self.penumpang) >= self.kapasitas_maks

  def proses_masuk_penumpang(self, arah_lift):
    """Meminta input jumlah orang dan tujuan saat lift berhenti di suatu lantai."""
    nama_skrg = self.ke_nama(self.posisi_indeks)
    sisa_slot = self.kapasitas_maks - len(self.penumpang)

    print(
        f"   >>> Pintu terbuka di Lantai {nama_skrg}! (Sisa kapasitas:"
        f" {sisa_slot} orang)"
    )

    while True:
      try:
        jml = int(
            input(
                f"   Berapa orang yang masuk di Lantai {nama_skrg}? (1 -"
                f" {sisa_slot}): "
            )
        )
        if 1 <= jml <= sisa_slot:
          break
        print(f"   Masukkan angka antara 1 sampai {sisa_slot}!")
      except ValueError:
        print("   Masukkan angka yang valid!")

    while True:
      tujuan_str = (
          input(f"   Mau {arah_lift} ke lantai berapa? (D / 1-7): ")
          .strip()
          .upper()
      )
      idx_tujuan = self.ke_indeks(tujuan_str)

      if idx_tujuan is None:
        print("   Lantai tidak valid! Pilih D atau 1-7.")
        continue
      if arah_lift == "TURUN" and idx_tujuan >= self.posisi_indeks:
        print(
            f"   Error: Arah lift sedang TURUN, tujuan harus di bawah Lantai"
            f" {nama_skrg}!"
        )
        continue
      if arah_lift == "NAIK" and idx_tujuan <= self.posisi_indeks:
        print(
            f"   Error: Arah lift sedang NAIK, tujuan harus di atas Lantai"
            f" {nama_skrg}!"
        )
        continue

      self.penumpang.extend([idx_tujuan] * jml)
      print(
          f"   [OK] {jml} orang masuk menuju Lantai {tujuan_str}. (Total isi:"
          f" {len(self.penumpang)}/{self.kapasitas_maks})\n"
      )
      break

  def jalan_otomatis(self):
    """Lift berjalan otomatis mengantar semua penumpang sampai lift kosong."""
    while self.penumpang:
      # PERBAIKAN: Gunakan self.penumpang[0] untuk mengambil tujuan penumpang pertama
      arah = 1 if self.penumpang[0] > self.posisi_indeks else -1
      teks_arah = "NAIK" if arah == 1 else "TURUN"

      time.sleep(0.6)
      self.posisi_indeks += arah
      nama_skrg = self.ke_nama(self.posisi_indeks)

      print(
          f"\n[Posisi: Lantai {nama_skrg}] | Arah: {teks_arah} | Isi:"
          f" {len(self.penumpang)}/{self.kapasitas_maks}"
      )

      # 1. Cek apakah ada penumpang di dalam lift yang sampai tujuan di lantai ini
      if self.posisi_indeks in self.penumpang:
        keluar = self.penumpang.count(self.posisi_indeks)
        self.penumpang = [t for t in self.penumpang if t != self.posisi_indeks]
        print(
            f"   -> {keluar} orang KELUAR di Lantai {nama_skrg}. (Sisa di"
            f" lift: {len(self.penumpang)})"
        )

      # Jika lift sudah kosong setelah ada yang keluar, hentikan perjalanan
      if not self.penumpang:
        print("   -> Semua penumpang sudah sampai tujuan.")
        break

      # Jangan tanya panggilan di lantai ujung paling atas (7) atau paling bawah (D)
      if self.posisi_indeks == 0 or self.posisi_indeks == 7:
        continue

      # 2. Simulasi panggilan dari lantai yang dilewati
      panggilan = (
          input(
              f"   Apakah ada yang mau {teks_arah} dari Lantai {nama_skrg}?"
              " (y/n): "
          )
          .strip()
          .lower()
      )

      if panggilan == "y":
        if self.apakah_penuh():
          print(
              f"   -> [SKIP!] Lift sudah PENUH"
              f" ({self.kapasitas_maks}/{self.kapasitas_maks}). Melewati"
              f" Lantai {nama_skrg}!"
          )
          # Catat lantai yang di-skip supaya nanti dijemput setelah lift kosong
          if (self.posisi_indeks, teks_arah) not in self.antrean_skip:
            self.antrean_skip.append((self.posisi_indeks, teks_arah))
        else:
          self.proses_masuk_penumpang(teks_arah)


def mulai():
  lift = Lift(kapasitas_maks=17)
  print("=== SIMULASI LIFT OTOMATIS (Lantai D, 1 - 7) ===")

  while True:
    # Cek apakah ada panggilan yang tadi kena SKIP saat lift penuh
    if lift.antrean_skip:
      idx_jemput, arah_jemput = lift.antrean_skip.pop(0)
      nama_jemput = lift.ke_nama(idx_jemput)
      print(
          "\n=================================================="
          "\n[Info] Lift kembali menjemput panggilan dari Lantai"
          f" {nama_jemput} yang tadi di-skip..."
      )
      time.sleep(0.8)
      lift.posisi_indeks = idx_jemput
      lift.proses_masuk_penumpang(arah_jemput)
      lift.jalan_otomatis()
      continue

    print(
        "\n=================================================="
        f"\nLift standby di Lantai [{lift.ke_nama(lift.posisi_indeks)}] (Kosong)"
    )
    asal = (
        input("Kamu berada di lantai berapa? (D / 1-7, atau 'keluar'): ")
        .strip()
        .upper()
    )

    if asal == "KELUAR":
      print("Sistem lift dinonaktifkan. Terima kasih telah menggunakan layanan gedung ini.")
      break

    idx_asal = lift.ke_indeks(asal)
    if idx_asal is None:
      print("Lantai tidak valid! Masukkan D atau 1-7.")
      continue

    arah_user = input("Mau NAIK atau TURUN? (naik/turun): ").strip().upper()
    if arah_user not in ["NAIK", "TURUN"]:
      print("Pilihan tidak valid! Ketik 'naik' atau 'turun'.")
      continue
    if asal == "D" and arah_user == "TURUN":
      print("Sudah di lantai dasar (D), tidak bisa turun lagi!")
      continue
    if asal == "7" and arah_user == "NAIK":
      print("Sudah di lantai paling atas (7), tidak bisa naik lagi!")
      continue

    # Lift menjemput user ke lantai asal
    if lift.posisi_indeks != idx_asal:
      print(
          "\n[Lift Bergerak] Menjemput dari Lantai"
          f" {lift.ke_nama(lift.posisi_indeks)} ke Lantai {asal}..."
      )
      time.sleep(0.8)
      lift.posisi_indeks = idx_asal

    # User masuk dan menentukan tujuan
    lift.proses_masuk_penumpang(arah_user)

    # Lift langsung berjalan otomatis mengantar penumpang!
    lift.jalan_otomatis()


if __name__ == "__main__":
  mulai()
