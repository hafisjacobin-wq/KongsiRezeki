from flask import Flask, render_template_string, request, redirect, url_for
import time
import os
import re
import urllib.parse
import psycopg2
from psycopg2.extras import RealDictCursor

app = Flask(__name__)

DATABASE_URL = os.environ.get("DATABASE_URL")

def get_db():
    return psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)

def get_all_foods():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM foods ORDER BY id ASC")
    rows = cur.fetchall()
    cur.close(); conn.close()
    return [dict(r) for r in rows]

def get_food(fid):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM foods WHERE id = %s", (fid,))
    row = cur.fetchone()
    cur.close(); conn.close()
    return dict(row) if row else None

def cleanup():
    conn = get_db()
    cur = conn.cursor()
    sekarang = int(time.time())
    cur.execute("DELETE FROM foods WHERE status='SUDAH DIAMBIL' AND booked_at IS NOT NULL AND %s - booked_at > 10800", (sekarang,))
    conn.commit()
    cur.close(); conn.close()

def bersih_phone(phone):
    p = re.sub(r'\D', '', phone or '')
    if p.startswith('0'):
        p = '60' + p[1:]
    return p

AREAS = ["Pekan Sungai Besi", "Kg Malaysia Tambahan", "Desa Tasik", "Sri Petaling"]

@app.route("/")
def home():
    cleanup()
    foods = get_all_foods()
    area = request.args.get("area", "Semua")
    if area != "Semua":
        foods = [f for f in foods if f["area"] == area]

    # Buat link SHARE untuk setiap post
    for f in foods:
        share_msg = f"""🍱 *KONGSI REZEKI - SUNGAI BESI* 🍱

Assalamualaikum warga Kg Malaysia Tambahan!

Ada infaq baru:

🍱 *{f['nama']}*
👤 Dari: {f['peniaga']}
📍 Lokasi: {f['area']}
⏰ Baru post - Boleh ambil sekarang

Siapa cepat dia dapat! Booking kat sini:
👉 https://kongsirezeki-sungaibesi.onrender.com

Jangan buang makanan, kongsi rezeki."""
        f['share_link'] = "https://wa.me/?text=" + urllib.parse.quote(share_msg)

        # Link WhatsApp terus kat pemberi
        if f.get('phone'):
            booking_msg = f"Saya nak booking {f['nama']} di {f['area']} - KONGSI REZEKI"
            f['wa_pemberi'] = f"https://wa.me/{f['phone']}?text=" + urllib.parse.quote(booking_msg)
        else:
            f['wa_pemberi'] = ""

    return render_template_string(TEMPLATE, foods=foods, area_pilih=area, areas=AREAS)

@app.route("/book/<int:fid>")
def book(fid):
    cleanup()
    f = get_food(fid)
    if f and f["status"] == "ADA":
        conn = get_db(); cur = conn.cursor()
        cur.execute("UPDATE foods SET status='SUDAH DIAMBIL', booked_at=%s WHERE id=%s", (int(time.time()), fid))
        conn.commit(); cur.close(); conn.close()
    return redirect(url_for("qr_page", fid=fid))

@app.route("/qr/<int:fid>")
def qr_page(fid):
    cleanup()
    f = get_food(fid)
    if f:
        kod = f"KONGSI-REZEKI-{f['id']}"
        qr_link = f"https://api.qrserver.com/v1/create-qr-code/?size=250x250&data={kod}"
        return render_template_string(QR_TEMPLATE, f=f, kod=kod, qr_link=qr_link)
    return redirect(url_for("home"))

@app.route("/post", methods=["POST"])
def post():
    cleanup()
    nama = request.form.get("makanan", "").strip()
    peniaga = request.form.get("nama", "").strip()
    phone_raw = request.form.get("phone", "").strip()
    phone = bersih_phone(phone_raw)
    area = request.form.get("area", "")
    if nama and peniaga:
        conn = get_db(); cur = conn.cursor()
        # Cuba simpan dengan phone, kalau database lama takde column phone lagi, fallback
        try:
            cur.execute("INSERT INTO foods (nama, peniaga, area, kategori, status, phone) VALUES (%s,%s,%s,'PASAR MALAM','ADA',%s)", (nama, peniaga, area, phone))
        except:
            conn.rollback()
            cur.execute("INSERT INTO foods (nama, peniaga, area, kategori, status) VALUES (%s,%s,%s,'PASAR MALAM','ADA')", (nama, peniaga, area))
        conn.commit(); cur.close(); conn.close()
    return redirect(url_for("home"))

TEMPLATE = """
<!DOCTYPE html>
<html><head><meta name="viewport" content="width=device-width, initial-scale=1"><title>KONGSI REZEKI</title>
<style>
*{box-sizing:border-box} body{margin:0;font-family:sans-serif;background:#FFF8E1}
.header{background:#0B3D2E;color:white;text-align:center;padding:20px 15px 25px;border-radius:0 0 20px 20px}
.header h1{margin:0;font-size:28px;letter-spacing:1px}
.header p{margin:5px 0 0;color:#C8E6C9;font-size:12px;letter-spacing:1px}
.tabs{display:flex;gap:8px;overflow-x:auto;padding:12px;background:#FFF8E1;white-space:nowrap}
.tabs a{background:white;padding:8px 14px;border-radius:20px;text-decoration:none;color:#333;font-size:13px;border:1px solid #eee}
.tabs a.active{background:#E53935;color:white}
.banner{background:#0B3D2E;color:white;margin:5px 15px 15px;padding:14px;border-radius:12px}
.banner b{font-size:13px}
.banner h2{margin:5px 0 0;font-size:18px}
.wrap{padding:0 15px 30px;max-width:650px;margin:auto}
.card{background:white;padding:16px;border-radius:14px;margin-bottom:14px;box-shadow:0 2px 8px rgba(0,0,0,0.06)}
.card small{color:#888;font-size:11px;letter-spacing:0.5px}
.card h3{margin:8px 0 4px;font-size:18px}
.card p{margin:2px 0;color:#555;font-size:14px}
.btn{display:block;text-align:center;padding:13px;border-radius:10px;text-decoration:none;font-weight:bold;font-size:14px;margin-top:10px}
.btn-book{background:#0B7A3E;color:white}
.btn-wa{background:#22C55E;color:white}
.btn-wa-pemberi{background:#075E54;color:white}
.btn-qr{background:#0B3D2E;color:white}
.btn-ambil{background:#999;color:white}
input,select{width:100%;padding:11px;border:1px solid #ddd;border-radius:8px;margin-bottom:10px}
</style></head>
<body>
<div class="header"><h1>🍲 KONGSI REZEKI</h1><p>SUNGAI BESI • 100% PERCUMA • 100% INFAQ</p></div>
<div class="tabs">
<a href="/?area=Semua" class="{{ 'active' if area_pilih=='Semua' else '' }}">Semua Sungai Besi</a>
{% for a in areas %}<a href="/?area={{ a }}" class="{{ 'active' if area_pilih==a else '' }}">{{ a }}</a>{% endfor %}
</div>
<div class="wrap">
<div class="banner"><b>🌙 MODE PASAR MALAM - SUNGAI BESI</b><h2>{{ foods|length }} Infaq Aktif • {{ area_pilih }}</h2></div>
{% for f in foods %}
<div class="card">
<small>{{ f.kategori }} • {{ f.area }}</small>
<h3>{{ f.nama }}</h3>
<p><b>{{ f.peniaga }}</b></p>
<p>📍 Pekan suara sungai besi</p>
<p>🕒 Baru post • Boleh ambil sekarang • {{ f.status }}</p>
{% if f.status == "ADA" %}
<a class="btn btn-book" href="/book/{{ f.id }}">BOOKING - LOCK UNTUK SAYA</a>
{% if f.wa_pemberi %}
<a class="btn btn-wa-pemberi" href="{{ f.wa_pemberi }}" target="_blank">💬 WHATSAPP PEMBERI ({{ f.phone }})</a>
{% endif %}
{% else %}
<span class="btn btn-ambil">SUDAH DIAMBIL ✅ - Akan hilang dalam 3 jam</span>
<a class="btn btn-qr" href="/qr/{{ f.id }}">LIHAT QR 📷</a>
{% endif %}
<a class="btn btn-wa" href="{{ f.share_link }}" target="_blank">📱 SHARE KE WHATSAPP GROUP</a>
</div>
{% endfor %}
{% if foods|length == 0 %}<div class="card" style="text-align:center">Tiada makanan untuk area ni.</div>{% endif %}
<hr>
<h3>🤲 Nak Infaq?</h3>
<form action="/post" method="POST">
<input name="nama" placeholder="Nama Kau / Nama Gerai" required>
<input type="tel" name="phone" placeholder="No Telefon - cth: 012-3456789" required>
<input name="makanan" placeholder="Makanan - cth: Kuih 10 biji" required>
<select name="area">{% for a in areas %}<option>{{ a }}</option>{% endfor %}</select>
<button class="btn btn-book" type="submit" style="border:none;width:100%;cursor:pointer">POST INFAQ</button>
</form>
</div></body></html>
"""

QR_TEMPLATE = """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><title>QR - KONGSI REZEKI</title></head>
<body style="font-family:sans-serif;text-align:center;padding:20px;background:#FFF8E1;max-width:500px;margin:auto">
<div style="background:#0B3D2E;color:white;padding:18px;border-radius:0 0 20px 20px"><h1 style="margin:0">🍲 KONGSI REZEKI</h1></div>
<h2>✅ BERJAYA BOOKING!</h2><h3>{{ f.nama }}</h3><p>Peniaga: {{ f.peniaga }}<br>Area: {{ f.area }}</p>
<p><b>Tunjuk QR ni kat peniaga untuk ambil makanan</b></p>
<img src="{{ qr_link }}" style="border:10px solid white;border-radius:15px;box-shadow:0 2px 10px #ccc"><br>
<p>Kod: <b>{{ kod }}</b></p><p>Makanan ni akan hilang dalam 3 jam</p><br>
<a href="/" style="background:#0B7A3E;color:white;padding:12px 20px;border-radius:8px;text-decoration:none;font-weight:bold">BALIK KE LIST ⬅️</a>
</body></html>
"""

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=False, host="0.0.0.0", port=port)
