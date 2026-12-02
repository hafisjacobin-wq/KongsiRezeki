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

def init_db():
    # Auto betulkan table kalau column tak cukup - ni yang buat error tadi
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("""CREATE TABLE IF NOT EXISTS foods (
            id SERIAL PRIMARY KEY,
            nama TEXT, pemberi TEXT, phone TEXT, area TEXT, kuantiti TEXT,
            status TEXT DEFAULT 'ADA', kategori TEXT DEFAULT 'KONGSI REZEKI',
            created_at BIGINT, penerima TEXT, phone_penerima TEXT, booked_at BIGINT
        )""")
        # Tambah column kalau table lama takde
        for col, tipe in [("penerima","TEXT"),("phone_penerima","TEXT"),("booked_at","BIGINT"),("kategori","TEXT"),("created_at","BIGINT")]:
            cur.execute(f"ALTER TABLE foods ADD COLUMN IF NOT EXISTS {col} {tipe}")
        conn.commit()
        cur.close(); conn.close()
    except Exception as e:
        print("init_db error:", e)

init_db()

def get_all_foods():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM foods ORDER BY id ASC")
    rows = cur.fetchall()
    cur.close(); conn.close()
    return [dict(r) for r in rows]

def cleanup():
    try:
        conn = get_db()
        cur = conn.cursor()
        sekarang = int(time.time())
        cur.execute("DELETE FROM foods WHERE status='SUDAH DIAMBIL' AND booked_at IS NOT NULL AND %s - booked_at > 10800", (sekarang,))
        conn.commit()
        cur.close(); conn.close()
    except:
        pass

def bersih_phone(phone):
    p = re.sub(r'\D', '', phone or '')
    if p.startswith('0'):
        p = '60' + p[1:]
    return p

AREAS = ["Pekan Sg Besi", "Kg Malaysia Tambahan", "Desa Tasik", "Sri Petaling"]

@app.route("/")
def home():
    init_db()
    cleanup()
    foods = get_all_foods()
    area = request.args.get("area", "Semua")
    if area != "Semua":
        foods = [f for f in foods if f["area"] == area]
    for f in foods:
        text = f"🍱 *KONGSI REZEKI* 🍱\n\nAda infaq baru:\n\n🍱 *{f.get('nama','')}*\n👤 Dari: {f.get('pemberi','')}\n📍 Lokasi: {f.get('area','')}\n⏰ Baru post - Boleh ambil sekarang\n\nSiapa cepat dia dapat! Booking kat sini:\n👉 https://kongsirezeki.onrender.com\n\nJangan buang makanan, kongsi rezeki."
        f['share_link'] = "https://wa.me/?text=" + urllib.parse.quote(text)
    return render_template_string(TEMPLATE, foods=foods, areas=AREAS, area_pilih=area)

@app.route("/tambah", methods=["POST"])
def tambah():
    try:
        init_db()
        nama = request.form.get("nama")
        pemberi = request.form.get("pemberi")
        phone = bersih_phone(request.form.get("phone"))
        area = request.form.get("area")
        kuantiti = request.form.get("kuantiti")
        conn = get_db()
        cur = conn.cursor()
        cur.execute("INSERT INTO foods (nama, pemberi, phone, area, kuantiti, status, kategori, created_at) VALUES (%s,%s,%s,%s,%s,'ADA','KONGSI REZEKI',%s)", (nama, pemberi, phone, area, kuantiti, int(time.time())))
        conn.commit()
        cur.close(); conn.close()
    except Exception as e:
        print("tambah error:", e)
    return redirect(url_for("home"))

@app.route("/booking/<int:fid>", methods=["POST"])
def booking(fid):
    nama_penerima = request.form.get("nama_penerima")
    phone_penerima = bersih_phone(request.form.get("phone_penerima"))
    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE foods SET status='BOOKED', penerima=%s, phone_penerima=%s, booked_at=%s WHERE id=%s", (nama_penerima, phone_penerima, int(time.time()), fid))
    conn.commit()
    cur.close(); conn.close()
    return redirect(url_for("home"))

@app.route("/siap/<int:fid>")
def siap(fid):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE foods SET status='SUDAH DIAMBIL' WHERE id=%s", (fid,))
    conn.commit()
    cur.close(); conn.close()
    return redirect(url_for("home"))

@app.route("/padam/<int:fid>")
def padam(fid):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM foods WHERE id=%s", (fid,))
    conn.commit()
    cur.close(); conn.close()
    return redirect(url_for("home"))

TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>KONGSI REZEKI</title>
<style>
body{font-family:Arial,sans-serif;margin:0;background:#f6f6f6}
.header{background:#1a7a3a;color:#fff;padding:16px;text-align:center}
.header h1{margin:0;font-size:26px}
.header p{margin:4px 0 0;font-size:13px}
.banner{background:#e8f5e9;padding:14px;text-align:center;border-bottom:2px solid #1a7a3a}
.banner b{font-size:18px}
.banner h2{margin:6px 0 0;font-size:14px;font-weight:normal}
.filter{display:flex;gap:8px;flex-wrap:wrap;justify-content:center;padding:12px}
.filter a{background:#fff;border:1px solid #ddd;padding:8px 14px;border-radius:20px;text-decoration:none;color:#333;font-size:13px}
.filter a.active{background:#1a7a3a;color:#fff}
.card{background:#fff;margin:12px;border-radius:12px;padding:14px;box-shadow:0 1px 4px rgba(0,0,0,0.08)}
.card h3{margin:0 0 6px}
.btn{display:inline-block;background:#1a7a3a;color:#fff;padding:10px 14px;border-radius:8px;text-decoration:none;font-size:14px;border:none;cursor:pointer}
.btn-share{background:#25D366}
input,select{width:100%;padding:10px;margin:6px 0;border:1px solid #ddd;border-radius:8px;box-sizing:border-box}
.form-box{background:#fff;margin:12px;padding:14px;border-radius:12px}
</style>
</head>
<body>
<div class="header"><h1>🍱 KONGSI REZEKI</h1><p>100% PERCUMA • 100% INFAQ</p></div>
<div class="banner"><b>🍲 KONGSI REZEKI</b><h2>{{ foods|length }} Infaq Aktif • {{ area_pilih }}</h2></div>
<div class="filter">
<a href="/?area=Semua" class="{{ 'active' if area_pilih=='Semua' else '' }}">Semua</a>
{% for a in areas %}<a href="/?area={{ a }}" class="{{ 'active' if area_pilih==a else '' }}">{{ a }}</a>{% endfor %}
</div>
<div class="form-box"><h3>🍱 Kongsi Makanan</h3>
<form action="/tambah" method="POST">
<input name="nama" placeholder="Nama makanan cth: Nasi Lemak 30 bungkus" required>
<input name="pemberi" placeholder="Nama pemberi" required>
<input name="phone" placeholder="No WhatsApp pemberi" required>
<select name="area" required>{% for a in areas %}<option value="{{ a }}">{{ a }}</option>{% endfor %}</select>
<input name="kuantiti" placeholder="Kuantiti cth: 30" required>
<button class="btn" type="submit">Post Infaq</button>
</form></div>
{% for f in foods %}
<div class="card"><h3>🍱 {{ f['nama'] }}</h3>
<p>👤 Dari: {{ f['pemberi'] }}<br>📍 Lokasi: {{ f['area'] }}<br>📦 Kuantiti: {{ f['kuantiti'] }}<br>📌 Status: {{ f['status'] }}</p>
{% if f['status']=='ADA' %}
<form action="/booking/{{ f['id'] }}" method="POST">
<input name="nama_penerima" placeholder="Nama penerima" required>
<input name="phone_penerima" placeholder="No WhatsApp penerima" required>
<button class="btn" type="submit">Booking Sekarang</button></form>
<a class="btn btn-share" href="{{ f['share_link'] }}" target="_blank">Share WhatsApp</a>
{% elif f['status']=='BOOKED' %}<p>✅ Dibooking oleh: {{ f['penerima'] }}</p><a class="btn" href="/siap/{{ f['id'] }}">Sudah Diambil</a>{% endif %}
<br><a href="/padam/{{ f['id'] }}" style="color:red;font-size:12px">Padam</a></div>
{% endfor %}
</body></html>
"""

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
