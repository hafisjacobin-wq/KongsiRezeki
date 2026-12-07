from flask import Flask, render_template_string, request, redirect, url_for
import os
import time

app = Flask(__name__)

# --- DATA ---
AREAS = ["Pekan Sungai Besi", "Kg Malaysia Tambahan", "Desa Tasik", "Sri Petaling"]

foods = [
    {"id": 1, "nama": "Nasi lemak 30 bungkus", "peniaga": "sri tujuh", "area": "Desa Tasik", "kategori": "PASAR MALAM", "status": "ADA", "booked_at": None},
    {"id": 2, "nama": "Nasi lemak 30 bungkus", "peniaga": "Warung Cik ani", "area": "Kg Malaysia Tambahan", "kategori": "RUNNER", "status": "ADA", "booked_at": None},
    {"id": 3, "nama": "Kuih Muih 30 biji", "peniaga": "Makcik Leha", "area": "Pekan Sungai Besi", "kategori": "PASAR MALAM", "status": "ADA", "booked_at": None},
    {"id": 4, "nama": "Apam Balik 20 biji", "peniaga": "Abang Apam", "area": "Kg Malaysia Tambahan", "kategori": "PASAR MALAM", "status": "ADA", "booked_at": None},
    {"id": 5, "nama": "Nasi Lemak 15 bungkus", "peniaga": "Kak Ros", "area": "Desa Tasik", "kategori": "PASAR MALAM", "status": "ADA", "booked_at": None},
]

# --- HELPER ---
def cleanup():
    global foods
    now = time.time()
    foods = [
        f for f in foods
        if not (f["status"] == "SUDAH DIAMBIL" and f["booked_at"] and now - f["booked_at"] > 10800)
    ]

def find_food(fid):
    for f in foods:
        if f["id"] == fid:
            return f
    return None

# --- ROUTES ---
@app.route("/")
def home():
    cleanup()
    area = request.args.get("area", "Semua")
    papar = foods if area == "Semua" else [f for f in foods if f["area"] == area]
    return render_template_string(TEMPLATE, foods=papar, area_pilih=area, areas=AREAS)

@app.route("/book/<int:fid>")
def book(fid):
    cleanup()
    f = find_food(fid)
    if f and f["status"] == "ADA":
        f["status"] = "SUDAH DIAMBIL"
        f["booked_at"] = time.time()
    return redirect(url_for("qr_page", fid=fid))

@app.route("/qr/<int:fid>")
def qr_page(fid):
    cleanup()
    f = find_food(fid)
    if not f:
        return redirect(url_for("home"))
    kod = f"KONGSI-REZEKI-{f['id']}"
    qr_link = f"https://api.qrserver.com/v1/create-qr-code/?size=250x250&data={kod}"
    return render_template_string(QR_TEMPLATE, f=f, kod=kod, qr_link=qr_link)

@app.route("/post", methods=["POST"])
def post():
    cleanup()
    nama = request.form.get("makanan", "").strip()
    peniaga = request.form.get("nama", "").strip()
    area = request.form.get("area", "")

    if nama and peniaga:
        new_id = max([f["id"] for f in foods], default=0) + 1
        foods.append({
            "id": new_id,
            "nama": nama,
            "peniaga": peniaga,
            "area": area,
            "kategori": "PASAR MALAM",
            "status": "ADA",
            "booked_at": None,
        })
    return redirect(url_for("home"))

# --- TEMPLATE UTAMA ---
TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>KONGSI REZEKI</title>
<style>
    * { box-sizing: border-box }
  body { margin: 0; font-family: sans-serif; background: #FFF8E1 }
  .header { background: #0B3D2E; color: white; text-align: center; padding: 20px 15px 25px; border-radius: 0 0 20px 20px }
  .header img { width: 85px; height: 85px; border-radius: 50%; background: white; padding: 5px; object-fit: cover }
  .header h1 { margin: 5px 0 0; font-size: 28px; letter-spacing: 1px }
  .header p { margin: 5px 0 0; color: #C8E6C9; font-size: 12px; letter-spacing: 1px }
  .tabs { display: flex; gap: 8px; overflow-x: auto; padding: 12px; white-space: nowrap }
  .tabs a { background: white; padding: 8px 14px; border-radius: 20px; text-decoration: none; color: #333; font-size: 13px; border: 1px solid #eee }
  .tabs a.active { background: #E53935; color: white }
  .banner { background: #0B3D2E; color: white; margin: 5px 15px 15px; padding: 14px; border-radius: 12px }
  .banner b { font-size: 13px }
  .banner h2 { margin: 5px 0 0; font-size: 18px }
  .wrap { padding: 0 15px 30px; max-width: 650px; margin: auto }
  .card { background: white; padding: 16px; border-radius: 14px; margin-bottom: 14px; box-shadow: 0 2px 8px rgba(0,0,0,0.06) }
  .card small { color: #888; font-size: 11px; letter-spacing: 0.5px }
  .card h3 { margin: 8px 0 4px; font-size: 18px }
  .card p { margin: 2px 0; color: #555; font-size: 14px }
  .btn { display: block; text-align: center; padding: 13px; border-radius: 10px; text-decoration: none; font-weight: bold; font-size: 14px; margin-top: 10px }
  .btn-book { background: #0B7A3E; color: white }
  .btn-wa { background: #22C55E; color: white }
  .btn-qr { background: #0B3D2E; color: white }
  .btn-ambil { background: #999; color: white }
  input, select { width: 100%; padding: 11px; border: 1px solid #ddd; border-radius: 8px; margin-bottom: 10px }
  .poster { margin-top: 25px; border-radius: 14px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1) }
  .poster img { width: 100%; display: block }
  .footer { font-size: 12px; color: #888; text-align: center; margin-top: 15px }
</style>
</head>
<body>

<div class="header">
  <img src="/static/logo.jpg">
  <h1>KONGSI REZEKI</h1>
  <p>SUNGAI BESI • 100% PERCUMA • 100% INFAQ</p>
</div>

<div class="tabs">
  <a href="/?area=Semua" class="{{ 'active' if area_pilih=='Semua' else '' }}">Semua Sungai Besi</a>
  {% for a in areas %}
    <a href="/?area={{ a }}" class="{{ 'active' if area_pilih==a else '' }}">{{ a }}</a>
  {% endfor %}
</div>

<div class="wrap">
  <div class="banner">
    <b>🌙 MODE PASAR MALAM - SUNGAI BESI</b>
    <h2>{{ foods|length }} Infaq Aktif • {{ area_pilih }}</h2>
  </div>

  {% for f in foods %}
  <div class="card">
    <small>{{ f.kategori }} • {{ f.area }}</small>
    <h3>{{ f.nama }}</h3>
    <p><b>{{ f.peniaga }}</b></p>
    <p>📍 Pekan suara sungai besi</p>
    <p>🕒 Baru post • Boleh ambil sekarang • {{ f.status }}</p>

    {% if f.status == "ADA" %}
      <a class="btn btn-book" href="/book/{{ f.id }}">BOOKING - LOCK UNTUK SAYA</a>
    {% else %}
      <span class="btn btn-ambil">SUDAH DIAMBIL ✅ - Akan hilang dalam 3 jam</span>
      <a class="btn btn-qr" href="/qr/{{ f.id }}">LIHAT QR 📷</a>
    {% endif %}

    <a class="btn btn-wa" href="https://wa.me/?text={{ ('Saya nak booking ' + f.nama + ' di ' + f.area + ' - KONGSI REZEKI') | urlencode }}" target="_blank">📱 SHARE KE WHATSAPP GROUP</a>
  </div>
  {% endfor %}

  {% if foods|length == 0 %}
    <div class="card" style="text-align:center">Tiada makanan untuk area ni.</div>
  {% endif %}

  <hr>
  <h3>🤲 Nak Infaq?</h3>
  <form action="/post" method="POST">
    <input name="nama" placeholder="Nama Kau / Nama Gerai" required>
    <input name="makanan" placeholder="Makanan - cth: Kuih 10 biji" required>
    <select name="area">{% for a in areas %}<option>{{ a }}</option>{% endfor %}</select>
    <button class="btn btn-book" type="submit" style="border:none; width:100%; cursor:pointer">POST INFAQ</button>
  </form>

  <div class="poster">
    <img src="/static/staticsyarat-pax.jpg">
  </div>
  <p class="footer">Kongsi Rezeki • Sungai Besi • 100% Percuma • 100% Infaq</p>
</div>

</body>
</html>
"""

# --- TEMPLATE QR ---
QR_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>QR - KONGSI REZEKI</title>
</head>
<body style="font-family:sans-serif; text-align:center; padding:20px; background:#FFF8E1; max-width:500px; margin:auto">
  <div style="background:#0B3D2E; color:white; padding:18px; border-radius:0 0 20px 20px">
    <img src="/static/logo.jpg" style="width:70px; height:70px; border-radius:50%; background:white; padding:4px; object-fit:cover">
    <h1 style="margin:5px 0 0">KONGSI REZEKI</h1>
  </div>

  <h2>✅ BERJAYA BOOKING!</h2>
  <h3>{{ f.nama }}</h3>
  <p>Peniaga: {{ f.peniaga }}<br>Area: {{ f.area }}</p>
  <p><b>Tunjuk QR ni kat peniaga untuk ambil makanan</b></p>
  <img src="{{ qr_link }}" style="border:10px solid white; border-radius:15px; box-shadow:0 2px 10px #ccc"><br>
  <p>Kod: <b>{{ kod }}</b></p>
  <p>Makanan ni akan hilang dalam 3 jam</p><br>
  <a href="/" style="background:#0B7A3E; color:white; padding:12px 20px; border-radius:8px; text-decoration:none; font-weight:bold">BALIK KE LIST ⬅️</a>
</body>
</html>
"""

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=False, host="0.0.0.0", port=port)
