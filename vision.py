"""Kamera virtual + pengenalan gambar untuk menghitung orang di dalam lift.

Alur (mirip kamera CCTV di langit-langit lift):
    1. render_interior()  -> membuat GAMBAR tampak atas isi lift (lantai kotak-kotak, orang, pintu)
    2. detect_people()    -> mengenali kepala orang dari warna (kulit + rambut), lalu mengelompokkan
                             piksel yang bersambung (connected components); 1 kelompok = 1 orang
    3. Camera             -> menjalankan keduanya beberapa kali per detik dan menyimpan hasil terakhir

Jumlah orang yang tampil di GUI sekarang HASIL PENGENALAN GAMBAR ini, bukan len(daftar penumpang).
Karena memang berdasarkan gambar, hasilnya bisa meleset sesaat saat orang masih bergeser / bertumpuk
(misalnya sedang masuk lewat pintu) -- sama seperti kamera sungguhan.

Metode pengenalannya sengaja sederhana (computer vision klasik, tanpa model). Bagian ini mudah diganti
dengan model AI: cukup buat fungsi yang menerima gambar PIL dan mengembalikan list Detection,
lalu berikan ke Camera(detector=fungsi_anda).
"""
import base64
import io
import math
from collections import namedtuple

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFont
except ImportError as exc:  # pragma: no cover
    raise ImportError("Pillow belum terpasang. Jalankan: pip install pillow") from exc

import colorsys

# warna kepala orang (dipakai saat menggambar DAN saat mengenali)
SKIN = (231, 191, 152)
HAIR = (75, 54, 33)
TOLERANCE = 14                    # selisih warna per kanal yang masih dianggap "sama"

Detection = namedtuple("Detection", "x y r area")       # pusat (px), radius perkiraan (px), luas (px kecil)


# ---------------------------------------------------------------- geometri
def hsl(h, s, l):
    r, g, b = colorsys.hls_to_rgb(h / 360.0, l, s)
    return "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))


def _rgb(h, s, l):
    r, g, b = colorsys.hls_to_rgb(h / 360.0, l, s)
    return int(r * 255), int(g * 255), int(b * 255)


def rotated(cx, cy, a, lx, ly):
    """Titik lokal (lx, ly) diputar sudut a lalu digeser ke (cx, cy)."""
    return cx + lx * math.cos(a) - ly * math.sin(a), cy + lx * math.sin(a) + ly * math.cos(a)


def ellipse_poly(cx, cy, rx, ry, a, n=22):
    """Titik-titik poligon elips berpusat di (cx, cy), diputar sudut a. Mengembalikan list (x, y)."""
    pts = []
    for k in range(n):
        t = 2 * math.pi * k / n
        pts.append(rotated(cx, cy, a, rx * math.cos(t), ry * math.sin(t)))
    return pts


# ----------------------------------------------------------------- render
_FONT_CACHE = {}


def _font(size):
    if size in _FONT_CACHE:
        return _FONT_CACHE[size]
    font = None
    for name in ("DejaVuSans-Bold.ttf", "arialbd.ttf", "Arial Bold.ttf", "Helvetica.ttc", "LiberationSans-Bold.ttf"):
        try:
            font = ImageFont.truetype(name, size)
            break
        except OSError:
            continue
    if font is None:
        try:
            font = ImageFont.load_default(size)
        except TypeError:
            font = ImageFont.load_default()
    _FONT_CACHE[size] = font
    return font


def _draw_text_center(draw, xy, text, font, fill, outline):
    try:
        draw.text(xy, text, font=font, fill=fill, stroke_width=2, stroke_fill=outline, anchor="mm")
    except (ValueError, TypeError):                       # font bitmap lama: tanpa anchor
        draw.text((xy[0] - 4, xy[1] - 5), text, font=font, fill=fill)


def _draw_person(draw, p, px):
    x, y, a = p.draw
    cx, cy = x * px, y * px
    w, dd = p.w * px, p.d * px
    cloth, dark = _rgb(p.hue, 0.55, 0.52), _rgb(p.hue, 0.55, 0.36)
    for sgn in (-1, 1):                                         # lengan
        ax, ay = rotated(cx, cy, a, sgn * (w / 2 - w * 0.09), dd * 0.04)
        draw.polygon(ellipse_poly(ax, ay, w * 0.09, dd * 0.36, a), fill=dark)
    tx, ty = rotated(cx, cy, a, 0, dd * 0.05)                   # bahu / badan
    draw.polygon(ellipse_poly(tx, ty, w * 0.37, dd * 0.40, a), fill=cloth)
    hx, hy = rotated(cx, cy, a, 0, -dd * 0.02)                  # kepala
    hr = min(dd * 0.30, w * 0.20)
    draw.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=SKIN)
    pts = []                                                    # rambut (belakang kepala)
    for k in range(9):
        t = (0.15 + 0.70 * k / 8) * math.pi
        pts.append(rotated(hx, hy, a, hr * 0.92 * math.cos(t), hr * 0.92 * math.sin(t)))
    draw.polygon(pts, fill=HAIR)
    off = dd * 0.34                                             # nomor tujuan, selalu tegak
    ox, oy = cx - off * math.sin(a), cy + off * math.cos(a)
    _draw_text_center(draw, (ox, oy), str(p.dest), _font(max(9, int(dd * 0.36))), (255, 255, 255), (0, 0, 0))


def render_interior(e, W, H, cell, size=270):
    """Gambar tampak atas isi lift `e` (area W x H meter) sebagai gambar PIL size x size."""
    img = Image.new("RGB", (size, size))
    draw = ImageDraw.Draw(img)
    n = round(W / cell)
    cs = size / n
    for yy in range(n):                                         # lantai kotak-kotak
        for xx in range(n):
            draw.rectangle([xx * cs, yy * cs, (xx + 1) * cs - 1, (yy + 1) * cs - 1],
                           fill=(213, 218, 225) if (xx + yy) % 2 else (243, 245, 248))
    px = size / W
    people = list(e.passengers) + [l[0] for l in e.leaving]
    for p in people:
        if p.draw is not None:
            _draw_person(draw, p, px)
    door = (51, 65, 85)                                         # pintu di sisi bawah
    if e.mode == "service" and e.sub in ("unloading", "loading"):
        draw.rectangle([0, size - 6, size * 0.18, size], fill=door)
        draw.rectangle([size * 0.82, size - 6, size, size], fill=door)
    else:
        draw.rectangle([0, size - 6, size, size], fill=door)
    return img


# ------------------------------------------------------------ pengenalan
def _color_mask(img, color, tol=TOLERANCE):
    """Mask (0/255) piksel yang warnanya dekat `color`, dihitung per kanal R, G, B dengan operasi gambar PIL."""
    mask = None
    for ch, c in zip(img.split(), color):
        m = ch.point(lambda v, c=c: 255 if abs(v - c) <= tol else 0)
        mask = m if mask is None else ImageChops.multiply(mask, m)
    return mask


def detect_people(img, scale=3, min_area=6):
    """Hitung orang pada gambar tampak atas.

    1. Mask warna kulit dan rambut digabung  -> bentuk kepala
    2. Gambar diperkecil `scale` kali dan di-threshold (membuang noise)
    3. Piksel yang bersambung dikelompokkan (flood fill); tiap kelompok >= min_area = satu orang
    """
    head = ImageChops.lighter(_color_mask(img, SKIN), _color_mask(img, HAIR))
    try:
        small = head.reduce(scale)
    except AttributeError:                                       # Pillow lama
        small = head.resize((img.width // scale, img.height // scale), Image.BOX)
    small = small.point(lambda v: 255 if v >= 96 else 0)
    w, h = small.size
    buf = bytearray(small.tobytes())
    found = []
    for start in range(w * h):
        if not buf[start]:
            continue
        stack = [start]
        buf[start] = 0
        area = sx = sy = 0
        while stack:
            i = stack.pop()
            x, y = i % w, i // w
            area += 1
            sx += x
            sy += y
            if x > 0 and buf[i - 1]:
                buf[i - 1] = 0
                stack.append(i - 1)
            if x < w - 1 and buf[i + 1]:
                buf[i + 1] = 0
                stack.append(i + 1)
            if y > 0 and buf[i - w]:
                buf[i - w] = 0
                stack.append(i - w)
            if y < h - 1 and buf[i + w]:
                buf[i + w] = 0
                stack.append(i + w)
        if area >= min_area:
            found.append(Detection((sx / area + 0.5) * scale, (sy / area + 0.5) * scale,
                                   math.sqrt(area / math.pi) * scale, area))
    return found


def png_base64(img):
    """Gambar PIL -> data PNG base64 (untuk tk.PhotoImage(data=...))."""
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue())


# ----------------------------------------------------------------- kamera
class Shot:
    """Satu jepretan kamera: gambar + hasil pengenalan."""
    def __init__(self, img, detections):
        self.img = img
        self.detections = detections

    @property
    def count(self):
        return len(self.detections)


class Camera:
    """Kamera di langit-langit tiap lift. Mengambil gambar dan menghitung orang maksimal `fps` kali/detik."""

    def __init__(self, W, H, cell, size=270, fps=15, detector=detect_people, stable_frames=4):
        self.W, self.H, self.cell, self.size = W, H, cell, size
        self.interval = 1.0 / fps
        self.detector = detector
        self.stable_frames = stable_frames   # hasil dianggap benar bila sama selama sekian jepretan berturut-turut
        self._shots = {}      # id lift -> (Shot, waktu)
        self._stable = {}     # id lift -> [angka stabil, angka terakhir, jumlah berturut-turut]

    def capture(self, e, now):
        """Kembalikan (Shot, baru?). Gambar baru hanya dibuat kalau sudah lewat 1/fps detik."""
        old = self._shots.get(e.id)
        if old and 0 <= now - old[1] < self.interval:
            return old[0], False
        img = render_interior(e, self.W, self.H, self.cell, self.size)
        shot = Shot(img, self.detector(img))
        self._shots[e.id] = (shot, now)
        st = self._stable.setdefault(e.id, [0, None, 0])
        st[2] = st[2] + 1 if shot.count == st[1] else 1      # saat orang masih bergeser, hitungan bisa
        st[1] = shot.count                                   # meleset sesaat -> tunggu beberapa jepretan
        if st[2] >= self.stable_frames:                      # yang sama sebelum angka stabil diganti
            st[0] = shot.count
        return shot, True

    def count(self, e):
        """Jumlah orang (angka stabil) menurut kamera; 0 jika belum ada jepretan."""
        st = self._stable.get(e.id)
        return st[0] if st else 0

    def reset(self):
        self._shots.clear()
        self._stable.clear()
