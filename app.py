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
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("DELETE FROM foods WHERE expires_at < NOW()")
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
.btn-tambah { display: block; background: #16a34a; color: white; text-align: center; padding: 14px; border-radius: 12px; text-decoration: none; font-weight: 700; margin: 10px 0 20px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 16px; }
.card { background: white; border-radius: 16px; overflow: hidden; box-shadow: 0 2px 10px rgba(0,0,0,0.06); border: 1px solid #e2e8f0; }
.card img { width: 100%; height: 190px; object-fit: cover; background: #f1f5f9; }
.card-body { padding: 14px; }
.badge { display: inline-block; font-size: 11px; font-weight: 700; padding: 4px 10px; border-radius: 999px; margin-bottom: 8px; }
.badge-tersedia { background: #dcfce7; color: #166534; }
.badge-ditempah { background: #fef9c3; color: #854d0e; }
.card h3 { font-size: 17px; margin-bottom: 4px; }
.card p { font-size: 13px; color: #64748b; line-height: 1.5; }
.meta { font-size: 12px; color: #94a3b8; margin-top: 10px; }
.btn-row { display: flex; gap: 8px; margin-top: 12px; }
.btn { flex: 1; text-align: center; padding: 10px; border-radius: 10px; text-decoration: none; font-weight: 700; font-size: 14px; }
.btn-claim { background: #16a34a; color: white; }
.btn-wa { background: #25D366; color: white; }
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
<p>Jangan Bazir Makanan • Kongsi Dengan Jiran • Shah Alam</p>
</div>
<div class="container">
{% with messages = get_flashed_messages() %}
  {% if messages %}{% for m in messages %}<div class="flash">{{ m }}</div>{% endfor %}{% endif %}
{% endwith %}

{% if page == 'home' %}
<a href="/tambah" class="btn-tambah">+ Kongsi Makanan Saya</a>
<div class="filter">
<a href="/?area=Semua" class="{{ 'active' if area=='Semua' else '' }}">Semua</a>
<a href="/?area=Sungai Besi" class="{{ 'active' if area=='Sungai Besi' else '' }}">Sungai Besi</a>
<a href="/?area=Shah Alam" class="{{ 'active' if area=='Shah Alam' else '' }}">Shah Alam</a>
<a href="/?area=Subang" class="{{ 'active' if area=='Subang' else '' }}">Subang</a>
<a href="/?area=Klang" class="{{ 'active' if area=='Klang' else '' }}">Klang</a>
</div>
{% if foods %}
<div class="grid">
{% for f in foods %}
<div class="card">
{% if f.image_url %}<img src="{{ f.image_url }}">{% endif %}
<div class="card-body">
<span class="badge {{ 'badge-ditempah' if f.status=='Ditempah' else 'badge-tersedia' }}">{{ f.status or 'Tersedia' }}</span>
<h3>{{ f.title }}</h3>
<p>{{ f.description }}</p>
<div class="meta">📍 {{ f.area }} • {{ f.location }}<br>⏰ Tamat: {{ f.expires_at }} • 🍽️ {{ f.quantity }} Pax</div>
<div class="btn-row">
{% if f.status != 'Ditempah' %}<a href="/claim/{{ f.id }}" class="btn btn-claim">Saya Nak</a>{% endif %}
<a href="https://wa.me/{{ f.phone }}" target="_blank" class="btn btn-wa">WhatsApp</a>
</div>
<a href="/padam/{{ f.id }}" style="display:block;text-align:center;color:#ef4444;font-size:12px;margin-top:10px;text-decoration:none;">Padam Iklan</a>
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
<h2 style="margin-bottom:16px;">Kongsi Makanan</h2>
<form method="POST" enctype="multipart/form-data">
<label>Nama Makanan *</label><input name="title" required placeholder="cth: Nasi Lemak 10 Bungkus">
<label>Deskripsi</label><textarea name="description" rows="3" placeholder="Masih panas, halal..."></textarea>
<label>Gambar</label><input type="file" name="image" accept="image/*">
<label>Kawasan *</label><select name="area" required><option>Sungai Besi</option><option>Shah Alam</option><option>Subang</option><option>Klang</option><option>Petaling Jaya</option></select>
<label>Lokasi Ambil *</label><input name="location" required placeholder="cth: Seksyen 7, depan 7-Eleven">
<label>Nombor WhatsApp *</label><input name="phone" required placeholder="60123456789">
<label>Bilangan (Pax)</label><input name="quantity" type="number" value="1">
<label>Tamat Pada</label><input name="expires_at" type="datetime-local" required>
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
    area = request.args.get("area", "Semua")
    foods = get_all_foods()
    if area != "Semua":
        foods = [f for f in foods if f.get("area") == area]
    return render_template_string(HTML, page="home", foods=foods, area=area)

@app.route("/tambah", methods=["GET", "POST"])
def tambah():
    if request.method == "POST":
        try:
            title = request.form.get("title")
            description = request.form.get("description", "")
            area = request.form.get("area")
            location = request.form.get("location")
            phone = request.form.get("phone", "").replace("+", "").replace(" ", "").replace("-", "")
            quantity = request.form.get("quantity", "1")
            expires_raw = request.form.get("expires_at")
            expires_at = datetime.fromisoformat(expires_raw) if expires_raw else datetime.now(MY_TZ) + timedelta(hours=4)
            image_url = ""
            if "image" in request.files:
                file = request.files["image"]
                if file and file.filename != "":
                    image_url = ""
            conn = get_db()
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO foods (title, description, image_url, area, location, phone, quantity, expires_at, status, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'Tersedia', NOW())
            """, (title, description, image_url, area, location, phone, quantity, expires_at))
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

@app.route("/claim/<int:food_id>")
def claim(food_id):
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("UPDATE foods SET status='Ditempah' WHERE id=%s", (food_id,))
        conn.commit()
        cur.close()
        conn.close()
        flash("Ditempah! Sila WhatsApp pemberi segera.")
    except Exception as e:
        print(f"Claim Error: {e}")
    return redirect(url_for("home"))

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
