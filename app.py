import os
import psycopg2
import psycopg2.extras
from flask import Flask, render_template_string, request, redirect, url_for, flash
from datetime import datetime, timedelta
import pytz

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "kongsirezeki-secret")

DATABASE_URL = os.environ.get("DATABASE_URL")
MY_TZ = pytz.timezone("Asia/Kuala_Lumpur")

# --- PASSWORD PADAM - TUKAR SINI JE KALAU NAK TUKAR PASSWORD ---
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "rezeki123")

# ---------------- DATABASE ----------------

def get_db():
    conn = psycopg2.connect(DATABASE_URL, sslmode="require", connect_timeout=10)
    return conn

def get_all_foods():
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("SELECT * FROM foods ORDER BY created_at DESC")
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return rows
    except Exception as e:
        print(f"DB Error: {e}")
        return []

def cleanup():
    # AUTO DELETE LEPAS 3 JAM
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("DELETE FROM foods WHERE created_at < NOW() - INTERVAL '3 hours'")
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Cleanup Error: {e}")

# ---------------- TEMPLATE ----------------

HTML = """
<!DOCTYPE html>
<html lang="ms">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Kongsi Rezeki</title>
<style>
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f8fafc; color: #1e293b; }
.header { background: linear-gradient(135deg, #16a34a, #15803d); color: white; padding: 24px 16px; text-align: center; }
.header h1 { font-size: 28px; }
.header p { opacity: 0.9; margin-top: 6px; font-size: 14px; }
.container { max-width: 1100px; margin: 0 auto; padding: 16px; }
.filter { display: flex; gap: 8px; flex-wrap: wrap; margin: 16px 0; justify-content: center; }
.filter a { background: white; border: 1px solid #e2e8f0; padding: 8px 16px; border-radius: 999px; text-decoration: none; color: #334155; font-size: 14px; font-weight: 600; }
.filter a.active { background: #16a34a; color: white; border-color: #16a34a; }
.filter a.coming { opacity: 0.5; cursor: not-allowed; }
.subfilter { display: flex; gap: 8px; flex-wrap: wrap; margin: 0 0 16px; justify-content: center; }
.subfilter a { background: #dcfce7; padding: 6px 14px; border-radius: 999px; text-decoration: none; color: #166534; font-size: 13px; font-weight: 600; }
.subfilter a.active { background: #166534; color: white; }
.btn-tambah { display: block; background: #16a34a; color: white; text-align: center; padding: 14px; border-radius: 12px; text-decoration: none; font-weight: 700; margin: 10px 0 20px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 16px; }
.card { background: white; border-radius: 16px; overflow: hidden; box-shadow: 0 2px 10px rgba(0,0,0,0.06); border: 1px solid #e2e8f0; }
.card img { width: 100%; height: 190px; object-fit: cover; background: #f1f5f9; }
.card-body { padding: 14px; }
.pemberi { font-size: 13px; font-weight: 700; color: #15803d; margin-bottom: 4px; }
.card h3 { font-size: 17px; margin-bottom: 4px; }
.card p { font-size: 13px; color: #64748b; line-height: 1.5; }
.meta { font-size: 12px; color: #94a3b8; margin-top: 10px; }
.btn-row { display: flex; gap: 8px; margin-top: 12px; }
.btn { flex: 1; text-align: center; padding: 10px 6px; border-radius: 10px; text-decoration: none; font-weight: 700; font-size: 13px; }
.btn-wa { background: #25D366; color: white; }
.btn-share { background: #075E54; color: white; }
.btn-del { background: #fee2e2; color: #b91c1c; }
.empty { text-align: center; padding: 50px 20px; background: white; border-radius: 16px; color: #64748b; }
.form { background: white; padding: 20px; border-radius: 16px; max-width: 600px; margin: 0 auto; }
.form input, .form select, .form textarea { width: 100%; padding: 12px; margin: 8px 0 14px; border: 1px solid #e2e8f0; border-radius: 10px; font-size: 15px; }
.form button { width: 100%; padding: 14px; background: #16a34a; color: white; border: none; border-radius: 10px; font-weight: 700; font-size: 16px; }
.flash { background: #dcfce7; color: #166534; padding: 12px; border-radius: 10px; margin-bottom: 16px; text-align: center; font-weight: 600; }
</style>
</head>
<body>
<div class="header">
<h1>🍱 Kongsi Rezeki</h1>
<p>Jangan Bazir Makanan • Kongsi Dengan Jiran • Sungai Besi</p>
</div>
<div class="container">
{% with messages = get_flashed_messages() %}
  {% if messages %}{% for m in messages %}<div class="flash">{{ m }}</div>{% endfor %}{% endif %}
{% endwith %}

{% if page == 'home' %}
<a href="/tambah" class="btn-tambah">+ Kongsi Rezeki</a>
<div class="filter">
<a href="/?area=Sungai Besi" class="{{ 'active' if area=='Sungai Besi' else '' }}">Sungai Besi ✨</a>
<a href="#" onclick="return false;" class="coming">Shah Alam 🔒 Coming Soon</a>
<a href="#" onclick="return false;" class="coming">Subang 🔒 Coming Soon</a>
<a href="#" onclick="return false;" class="coming">Klang 🔒 Coming Soon</a>
</div>
<div class="subfilter">
<a href="/?area=Sungai Besi&sub=Semua" class="{{ 'active' if sub=='Semua' else '' }}">Semua Sg Besi</a>
<a href="/?area=Sungai Besi&sub=Kg Malaysia" class="{{ 'active' if sub=='Kg Malaysia' else '' }}">Kg Malaysia</a>
<a href="/?area=Sungai Besi&sub=Lain-lain" class="{{ 'active' if sub=='Lain-lain' else '' }}">Lain-lain</a>
</div>
{% if foods %}
<div class="grid">
{% for f in foods %}
<div class="card">
{% if f.image_url %}<img src="{{ f.image_url }}">{% endif %}
<div class="card-body">
<div class="pemberi">🤲 Oleh: {{ f.donor_name or 'Hamba Allah' }}</div>
<h3>{{ f.title }}</h3>
<p>{{ f.description }}</p>
<div class="meta">📍 {{ f.area }}{% if f.sub_area %} • {{ f.sub_area }}{% endif %} • {{ f.location }}<br>🍽️ {{ f.quantity }} Pax • ⏰ Hilang lepas 3 jam</div>
<div class="btn-row">
<a href="/padam/{{ f.id }}" class="btn btn-del">Padam</a>
<a href="https://wa.me/{{ f.phone }}" target="_blank" class="btn btn-wa">WhatsApp Pemberi</a>
<a href="https://wa.me/?text=🍱%20*Kongsi%20Rezeki%20-%20Sungai%20Besi*%0A🤲%20Oleh%3A%20{{ f.donor_name }}%0A{{ f.title }}%0A📍%20{{ f.sub_area }}%2C%20{{ f.location }}%0A🍽️%20{{ f.quantity }}%20Pax%20•%20⏰%203%20jam%20je%20ada%21%0A📲%20WhatsApp%20Pemberi%3A%20https%3A%2F%2Fwa.me%2F{{ f.phone }}" target="_blank" class="btn btn-share%0A%0A%F0%9F%91%89%20Tengok%20kat%20Kongsi%20Rezeki%20sini%3A%0Ahttps%3A%2F%2Fkongsirezeki.onrender.com%2F">Share Group</a>
</div>
</div>
</div>
{% endfor %}
</div>
{% else %}
<div class="empty"><h3>Tiada makanan lagi hari ni 😢</h3><p>Jadilah orang pertama kongsi rezeki hari ni.</p></div>
{% endif %}
{% endif %}

{% if page == 'tambah' %}
<div class="form">
<h2 style="margin-bottom:16px;">Kongsi Rezeki</h2>
<form method="POST" enctype="multipart/form-data">
<label>Nama Pemberi Infaq *</label><input name="donor_name" required placeholder="cth: Abang Lan / Kak Timah">
<label>Nama Makanan *</label><input name="title" required placeholder="cth: Nasi Lemak 10 Bungkus">
<label>Deskripsi</label><textarea name="description" rows="3" placeholder="Masih panas, halal..."></textarea>
<label>Gambar</label><input type="file" name="image" accept="image/*">
<label>Kawasan *</label><select name="area" required><option>Sungai Besi</option></select>
<label>Sub Kawasan Sungai Besi *</label><select name="sub_area" required><option>Kg Malaysia</option><option>Lain-lain</option></select>
<label>Lokasi Ambil *</label><input name="location" required placeholder="cth: Kg Malaysia, depan surau">
<label>Nombor WhatsApp *</label><input name="phone" required placeholder="60123456789">
<label>Bilangan (Pax)</label><input name="quantity" type="number" value="1">
<button type="submit">Kongsi Sekarang</button>
</form>
<p style="text-align:center;margin-top:12px;"><a href="/">← Balik</a></p>
</div>
{% endif %}

{% if page == 'padam' %}
<div class="form">
<h2 style="margin-bottom:8px;">🔒 Padam Iklan</h2>
<p style="font-size:14px;color:#64748b;margin-bottom:16px;">Hanya admin sahaja boleh padam. Sila masukkan password admin.</p>
<form method="POST">
<label>Password Admin *</label><input name="password" type="password" required placeholder="Masukkan password admin">
<button type="submit" style="background:#dc2626;">Padam Iklan Ini</button>
</form>
<p style="text-align:center;margin-top:12px;"><a href="/">← Batal / Balik</a></p>
</div>
{% endif %}

</div>
</body>
</html>
"""

# ---------------- ROUTES ----------------

@app.route("/")
def home():
    cleanup()
    area = request.args.get("area", "Sungai Besi")
    sub = request.args.get("sub", "Semua")
    # Hanya Sungai Besi je aktif
    if area != "Sungai Besi":
        area = "Sungai Besi"
    foods = get_all_foods()
    foods = [f for f in foods if f.get("area") == "Sungai Besi"]
    if sub != "Semua":
        foods = [f for f in foods if f.get("sub_area") == sub]
    return render_template_string(HTML, page="home", foods=foods, area=area, sub=sub)

@app.route("/tambah", methods=["GET", "POST"])
def tambah():
    if request.method == "POST":
        try:
            donor_name = request.form.get("donor_name")
            title = request.form.get("title")
            description = request.form.get("description", "")
            area = request.form.get("area", "Sungai Besi")
            sub_area = request.form.get("sub_area", "Kg Malaysia")
            location = request.form.get("location")
            phone = request.form.get("phone", "").replace("+", "").replace(" ", "").replace("-", "")
            quantity = request.form.get("quantity", "1")
            image_url = ""
            if "image" in request.files:
                file = request.files["image"]
                if file and file.filename != "":
                    image_url = ""
            conn = get_db()
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO foods (title, description, image_url, area, sub_area, donor_name, location, phone, quantity, expires_at, status, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, NOW() + INTERVAL '3 hours', 'Tersedia', NOW())
            """, (title, description, image_url, area, sub_area, donor_name, location, phone, quantity))
            conn.commit()
            cur.close()
            conn.close()
            flash("Terima kasih! Makanan anda dah dikongsi ❤️")
            return redirect(url_for("home"))
        except Exception as e:
            print(f"Tambah Error: {e}")
            flash("Gagal simpan. Cuba lagi.")
            return redirect(url_for("tambah"))
    return render_template_string(HTML, page="tambah")

@app.route("/padam/<int:food_id>", methods=["GET", "POST"])
def padam(food_id):
    if request.method == "POST":
        password = request.form.get("password", "")
        if password != ADMIN_PASSWORD:
            flash("Password salah! Tak boleh padam.")
            return redirect(url_for("padam", food_id=food_id))
        try:
            conn = get_db()
            cur = conn.cursor()
            cur.execute("DELETE FROM foods WHERE id=%s", (food_id,))
            conn.commit()
            cur.close()
            conn.close()
            flash("Iklan dah dipadam.")
        except Exception as e:
            print(f"Padam Error: {e}")
            flash("Gagal padam. Cuba lagi.")
        return redirect(url_for("home"))
    return render_template_string(HTML, page="padam")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
