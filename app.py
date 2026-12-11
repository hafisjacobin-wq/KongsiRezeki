import os
import base64
import psycopg2
import psycopg2.extras
from flask import Flask, render_template_string, request, redirect, url_for, flash, session

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", os.urandom(24).hex())

DATABASE_URL = os.environ.get("DATABASE_URL")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

# --- KAWASAN AKTIF ---
AREAS = ["Sungai Besi", "Taman Melawati"]
SUB_AREAS = {
    "Sungai Besi": ["Kg Malaysia", "Lain-lain"],
    "Taman Melawati": ["Taman Melawati", "Melawati Mall", "Kg Klang Gates", "Taman Desa Melawati"],
}

# --- KATEGORI ---
CATEGORIES = ["Makanan", "Barang Keperluan Asas", "Ubat-ubatan"]

SPONSORS = [
    {"id": 1, "name": "SPONSOR 1 - NAMA KEDAI", "desc": "Letak logo / gambar kedai kat sini", "image": ""},
    {"id": 2, "name": "SPONSOR 2 - NAMA KEDAI", "desc": "Letak logo / gambar kedai kat sini", "image": ""},
    {"id": 3, "name": "SPONSOR 3 - KOSONG", "desc": "Nak jadi penaja? WhatsApp Admin", "image": ""},
]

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
.catfilter { display: flex; gap: 8px; flex-wrap: wrap; margin: 0 0 16px; justify-content: center; }
.catfilter a { background: white; border: 1px solid #e2e8f0; padding: 8px 14px; border-radius: 999px; text-decoration: none; color: #334155; font-size: 13px; font-weight: 600; }
.catfilter a.active { background: #0f172a; color: white; border-color: #0f172a; }
.btn-tambah { display: block; background: #16a34a; color: white; text-align: center; padding: 14px; border-radius: 12px; text-decoration: none; font-weight: 700; margin: 10px 0 20px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 16px; }
.card { background: white; border-radius: 16px; overflow: hidden; box-shadow: 0 2px 10px rgba(0,0,0,0.06); border: 1px solid #e2e8f0; }
.card img { width: 100%; height: 190px; object-fit: cover; background: #f1f5f9; }
.card-body { padding: 14px; }
.pemberi { font-size: 13px; font-weight: 700; color: #15803d; margin-bottom: 4px; }
.badge-cat { display: inline-block; font-size: 11px; font-weight: 700; padding: 4px 8px; border-radius: 999px; margin-bottom: 6px; }
.badge-Makanan { background: #fef3c7; color: #92400e; }
.badge-Barang { background: #dbeafe; color: #1e40af; }
.badge-Ubat { background: #dcfce7; color: #166534; }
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
.form button:disabled { opacity: 0.6; }
.flash { background: #dcfce7; color: #166534; padding: 12px; border-radius: 10px; margin-bottom: 16px; text-align: center; font-weight: 600; }
.banner-wrap { margin-top: 30px; background: white; border-radius: 16px; overflow: hidden; border: 1px solid #e2e8f0; box-shadow: 0 2px 10px rgba(0,0,0,0.06); }
.banner-top { background: linear-gradient(135deg, #16a34a, #15803d); color: white; padding: 16px; text-align: center; }
.banner-flex { display: flex; flex-wrap: wrap; }
.banner-img { flex: 1; min-width: 280px; }
.banner-img img { width: 100%; height: 100%; object-fit: cover; display: block; }
.banner-sponsor { flex: 1; min-width: 280px; padding: 16px; background: #f8fafc; }
.sponsor-card { background: white; border: 1px solid #e2e8f0; border-radius: 12px; padding: 12px; margin-bottom: 10px; }
.sponsor-card.empty-slot { border-style: dashed; text-align: center; }
.sponsor-actions { display: flex; gap: 6px; margin-top: 8px; }
.sponsor-actions a { flex: 1; text-align: center; padding: 6px; border-radius: 8px; text-decoration: none; font-size: 12px; font-weight: 700; }
.btn-edit { background: #fef3c7; color: #92400e; }
.btn-padam-sponsor { background: #fee2e2; color: #b91c1c; }
</style>
</head>
<body>
<div class="header">
<h1 style="display:flex; align-items:center; justify-content:center; gap:10px;"><img src="/static/logo.jpg" style="width:48px; height:48px; border-radius:50%; background:white; padding:2px;"> Kongsi Rezeki</h1>
<p>Jangan Bazir Makanan • Kongsi Dengan Jiran • Sungai Besi • Taman Melawati</p>
</div>
<div class="container">
{% with messages = get_flashed_messages() %}
  {% if messages %}{% for m in messages %}<div class="flash">{{ m }}</div>{% endfor %}{% endif %}
{% endwith %}
{% if page == 'home' %}
<a href="/tambah" class="btn-tambah">+ Kongsi Rezeki</a>
<div class="filter">
<a href="/?area=Sungai Besi&kategori={{ kategori }}" class="{{ 'active' if area=='Sungai Besi' else '' }}">Sungai Besi ✨</a>
<a href="/?area=Taman Melawati&kategori={{ kategori }}" class="{{ 'active' if area=='Taman Melawati' else '' }}">Taman Melawati ✨</a>
<a href="#" onclick="return false;" class="coming">Shah Alam 🔒 Coming Soon</a>
<a href="#" onclick="return false;" class="coming">Subang 🔒 Coming Soon</a>
<a href="#" onclick="return false;" class="coming">Klang 🔒 Coming Soon</a>
</div>
<div class="subfilter">
<a href="/?area={{ area }}&sub=Semua&kategori={{ kategori }}" class="{{ 'active' if sub=='Semua' else '' }}">Semua {{ area }}</a>
{% for s in sub_list %}
<a href="/?area={{ area }}&sub={{ s }}&kategori={{ kategori }}" class="{{ 'active' if sub==s else '' }}">{{ s }}</a>
{% endfor %}
</div>
<div class="catfilter">
<a href="/?area={{ area }}&sub={{ sub }}&kategori=Semua" class="{{ 'active' if kategori=='Semua' else '' }}">Semua Kategori</a>
<a href="/?area={{ area }}&sub={{ sub }}&kategori=Makanan" class="{{ 'active' if kategori=='Makanan' else '' }}">🍚 Makanan</a>
<a href="/?area={{ area }}&sub={{ sub }}&kategori=Barang Keperluan Asas" class="{{ 'active' if kategori=='Barang Keperluan Asas' else '' }}">🧻 Barang Keperluan Asas</a>
<a href="/?area={{ area }}&sub={{ sub }}&kategori=Ubat-ubatan" class="{{ 'active' if kategori=='Ubat-ubatan' else '' }}">💊 Ubat-ubatan</a>
</div>
{% if foods %}
<div class="grid">
{% for f in foods %}
<div class="card">
{% if f.image_url %}<img src="{{ f.image_url }}">{% endif %}
<div class="card-body">
<div class="pemberi">🤲 Oleh: {{ f.donor_name or 'Hamba Allah' }}</div>
{% if f.kategori == 'Makanan' %}<span class="badge-cat badge-Makanan">🍚 Makanan</span>
{% elif f.kategori == 'Barang Keperluan Asas' %}<span class="badge-cat badge-Barang">🧻 Barang Keperluan Asas</span>
{% elif f.kategori == 'Ubat-ubatan' %}<span class="badge-cat badge-Ubat">💊 Ubat-ubatan</span>
{% else %}<span class="badge-cat badge-Makanan">🍚 {{ f.kategori or 'Makanan' }}</span>{% endif %}
<h3>{{ f.title }}</h3>
<p>{{ f.description }}</p>
<div class="meta">📍 {{ f.area }}{% if f.sub_area %} • {{ f.sub_area }}{% endif %} • {{ f.location }}<br>🍽️ {{ f.quantity }} Pax • ⏰ {% if f.kategori == 'Makanan' %}Hilang lepas 3 jam{% else %}Hilang lepas 3 hari{% endif %}</div>
<div class="btn-row">
<a href="/padam/{{ f.id }}" class="btn btn-del">Padam</a>
<a href="https://wa.me/{{ f.phone }}" target="_blank" class="btn btn-wa">WhatsApp Pemberi</a>
<a href="https://wa.me/?text=🍱%20*Kongsi%20Rezeki%20-%20{{ f.area }}*%0A🤲%20Oleh%3A%20{{ f.donor_name }}%0A{{ f.title }}%0A📍%20{{ f.sub_area }}%2C%20{{ f.location }}%0A🍽️%20{{ f.quantity }}%20Pax%20•%20⏰%203%20jam%20je%20ada%21%0A📲%20WhatsApp%20Pemberi%3A%20https%3A%2F%2Fwa.me%2F{{ f.phone }}%0A%0A%F0%9F%91%89%20Tengok%20kat%20Kongsi%20Rezeki%20sini%3A%0Ahttps%3A%2F%2Fkongsirezeki.onrender.com%2F" target="_blank" class="btn btn-share">Share Group</a>
</div>
</div>
</div>
{% endfor %}
</div>
{% else %}
<div class="empty"><h3>Tiada {{ kategori if kategori != 'Semua' else 'barang' }} lagi hari ni 😢</h3><p>Jadilah orang pertama kongsi rezeki hari ni.</p></div>
{% endif %}
<div class="banner-wrap">
  <div class="banner-top">
    <h2 style="font-size: 20px;">🕌 Gerobok Rezeki - Surau Jumaat Nahdatud Diniyyah</h2>
    <p style="font-size: 13px; opacity: 0.9; margin-top: 4px;">Dulu kita ada Bendera Putih. Sekarang kita ada Kongsi Rezeki.</p>
  </div>
  <div class="banner-flex">
    <div class="banner-img"><img src="/static/gerobok.jpg"></div>
    <div class="banner-sponsor">
      <h3 style="font-size: 16px; margin-bottom: 4px;">💛 Ditaja Oleh:</h3>
      <p style="font-size: 12px; color: #64748b; margin-bottom: 12px;">Terima kasih kepada penaja yang kongsi rezeki.</p>
      {% for s in sponsors %}
      <div class="sponsor-card {% if 'KOSONG' in s.name %}empty-slot{% endif %}">
        {% if s.image %}<img src="{{ s.image }}" style="width:100%; border-radius:8px; margin-bottom:8px;">{% endif %}
        <b style="font-size: 14px;">{{ s.name }}</b><br>
        <span style="font-size: 12px; color: #64748b;">{{ s.desc }}</span>
        <div class="sponsor-actions">
          <a href="/sponsor/edit/{{ s.id }}" class="btn-edit">✏️ Edit</a>
          <a href="/sponsor/padam/{{ s.id }}" class="btn-padam-sponsor">🗑️ Padam</a>
        </div>
      </div>
      {% endfor %}
      <p style="font-size: 11px; color: #94a3b8; text-align: center; margin-top: 10px;">🔒 Hanya Admin boleh Edit / Padam sponsor</p>
    </div>
  </div>
</div>
{% endif %}
{% if page == 'tambah' %}
<div class="form">
<h2 style="margin-bottom:16px;">Kongsi Rezeki</h2>
<form method="POST" enctype="multipart/form-data" onsubmit="this.querySelector('button').disabled=true; this.querySelector('button').innerText='Tengah Hantar...';">
<label>Nama Pemberi Infaq *</label><input name="donor_name" required placeholder="cth: Abang Lan / Kak Timah">
<label>Kategori *</label>
<select name="kategori" id="kategori" required onchange="updatePlaceholder()">
<option value="Makanan">🍚 Makanan</option>
<option value="Barang Keperluan Asas">🧻 Barang Keperluan Asas</option>
<option value="Ubat-ubatan">💊 Ubat-ubatan</option>
</select>
<label>Nama Makanan / Barang *</label><input name="title" id="title" required placeholder="cth: Nasi Lemak 10 Bungkus">
<label>Tujuan Infaq / Mohon Doa</label><textarea name="description" rows="3" placeholder="cth: Sedekah untuk arwah mak / Doakan anak saya sihat..."></textarea>
<label>Gambar</label><input type="file" name="image" accept="image/*">
<label>Kawasan *</label><select name="area" id="area" required onchange="updateSub()"><option>Sungai Besi</option><option>Taman Melawati</option></select>
<label>Sub Kawasan *</label><select name="sub_area" id="sub_area" required><option>Kg Malaysia</option><option>Lain-lain</option></select>
<label>Lokasi Ambil *</label><input name="location" required placeholder="cth: Kg Malaysia, depan surau">
<label>Nombor WhatsApp *</label><input name="phone" required placeholder="60123456789">
<label>Bilangan (Pax)</label><input name="quantity" type="number" value="1">
<button type="submit">Kongsi Sekarang</button>
</form>
<script>
function updateSub(){
  var a = document.getElementById('area').value;
  var s = document.getElementById('sub_area');
  var map = {
    'Sungai Besi': ['Kg Malaysia','Lain-lain'],
    'Taman Melawati': ['Taman Melawati','Melawati Mall','Kg Klang Gates','Taman Desa Melawati']
  };
  s.innerHTML = '';
  map[a].forEach(function(v){ var o=document.createElement('option'); o.text=v; s.add(o); });
}
function updatePlaceholder(){
  var k = document.getElementById('kategori').value;
  var t = document.getElementById('title');
  if(k === 'Makanan'){ t.placeholder = 'cth: Nasi Lemak 10 Bungkus'; }
  else if(k === 'Barang Keperluan Asas'){ t.placeholder = 'cth: Beras 5kg'; }
  else if(k === 'Ubat-ubatan'){ t.placeholder = 'cth: Paracetamol 1 Kotak'; }
}
</script>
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
{% if page == 'sponsor_edit' %}
<div class="form">
<h2 style="margin-bottom:8px;">✏️ Edit Sponsor</h2>
<p style="font-size:14px;color:#64748b;margin-bottom:16px;">Hanya admin sahaja boleh edit.</p>
<form method="POST">
<label>Password Admin *</label><input name="password" type="password" required placeholder="Masukkan password admin">
<label>Nama Sponsor *</label><input name="name" required value="{{ sponsor.name }}">
<label>Deskripsi</label><input name="desc" value="{{ sponsor.desc }}">
<label>Gambar Sponsor (cth: /static/kedai-ali.jpg)</label><input name="image" value="{{ sponsor.image }}">
<button type="submit">Simpan Sponsor</button>
</form>
<p style="text-align:center;margin-top:12px;"><a href="/">← Batal / Balik</a></p>
</div>
{% endif %}
{% if page == 'sponsor_padam' %}
<div class="form">
<h2 style="margin-bottom:8px;">🔒 Padam Sponsor</h2>
<p style="font-size:14px;color:#64748b;margin-bottom:16px;">Padam <b>{{ sponsor.name }}</b>? Hanya admin sahaja.</p>
<form method="POST">
<label>Password Admin *</label><input name="password" type="password" required placeholder="Masukkan password admin">
<button type="submit" style="background:#dc2626;">Padam Sponsor Ini</button>
</form>
<p style="text-align:center;margin-top:12px;"><a href="/">← Batal / Balik</a></p>
</div>
{% endif %}
</div>
</body>
</html>
"""

@app.route("/")
def home():
    cleanup()
    area = request.args.get("area", "Sungai Besi")
    sub = request.args.get("sub", "Semua")
    kategori = request.args.get("kategori", "Semua")
    if area not in AREAS:
        area = "Sungai Besi"
    foods = get_all_foods()
    foods = [f for f in foods if f.get("area") == area]
    if sub != "Semua":
        foods = [f for f in foods if f.get("sub_area") == sub]
    if kategori != "Semua":
        foods = [f for f in foods if (f.get("kategori") or "Makanan") == kategori]
    return render_template_string(HTML, page="home", foods=foods, area=area, sub=sub, sub_list=SUB_AREAS[area], sponsors=SPONSORS, kategori=kategori)

@app.route("/tambah", methods=["GET", "POST"])
def tambah():
    if request.method == "POST":
        try:
            donor_name = request.form.get("donor_name")
            title = request.form.get("title")
            kategori = request.form.get("kategori", "Makanan")
            if kategori not in CATEGORIES:
                kategori = "Makanan"
            description = request.form.get("description", "")
            area = request.form.get("area", "Sungai Besi")
            if area not in AREAS:
                area = "Sungai Besi"
            sub_area = request.form.get("sub_area", "Kg Malaysia")
            location = request.form.get("location")
            phone = request.form.get("phone", "").replace("+", "").replace(" ", "").replace("-", "")
            quantity = request.form.get("quantity", "1")
            image_url = ""
            f = request.files.get("image")
            if f and f.filename != "":
                data = f.read()
                if len(data) > 0 and len(data) < 1500000:
                    mime = f.mimetype or "image/jpeg"
                    b64 = base64.b64encode(data).decode("utf-8")
                    image_url = f"data:{mime};base64,{b64}"
            conn = get_db()
            cur = conn.cursor()
            if kategori == "Makanan":
                expire_sql = "NOW() + INTERVAL '3 hours'"
            else:
                expire_sql = "NOW() + INTERVAL '3 days'"
            try:
                cur.execute(f"""
                    INSERT INTO foods (title, description, image_url, area, sub_area, donor_name, location, phone, quantity, kategori, expires_at, status, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, {expire_sql}, 'Tersedia', NOW())
                """, (title, description, image_url, area, sub_area, donor_name, location, phone, quantity, kategori))
            except Exception:
                conn.rollback()
                cur.execute(f"""
                    INSERT INTO foods (title, description, image_url, area, sub_area, donor_name, location, phone, quantity, expires_at, status, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, {expire_sql}, 'Tersedia', NOW())
                """, (title, description, image_url, area, sub_area, donor_name, location, phone, quantity))
            conn.commit()
            cur.close()
            conn.close()
            flash("Terima kasih! Makanan anda dah dikongsi ❤️")
            return redirect(url_for("home", area=area))
        except Exception as e:
            print(f"Tambah Error: {e}")
            flash("Gagal simpan. Cuba lagi.")
            return redirect(url_for("tambah"))
    return render_template_string(HTML, page="tambah")

@app.route("/padam/<int:food_id>", methods=["GET", "POST"])
def padam(food_id):
    if request.method == "POST":
        password = request.form.get("password", "")
        if not ADMIN_PASSWORD or password != ADMIN_PASSWORD:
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

def find_sponsor(sponsor_id):
    for s in SPONSORS:
        if s["id"] == sponsor_id:
            return s
    return None

@app.route("/sponsor/edit/<int:sponsor_id>", methods=["GET", "POST"])
def sponsor_edit(sponsor_id):
    sponsor = find_sponsor(sponsor_id)
    if not sponsor:
        flash("Sponsor tak jumpa.")
        return redirect(url_for("home"))
    if request.method == "POST":
        if not ADMIN_PASSWORD or request.form.get("password", "") != ADMIN_PASSWORD:
            flash("Password salah! Tak boleh edit.")
            return redirect(url_for("sponsor_edit", sponsor_id=sponsor_id))
        sponsor["name"] = request.form.get("name", sponsor["name"])
        sponsor["desc"] = request.form.get("desc", sponsor["desc"])
        sponsor["image"] = request.form.get("image", sponsor["image"])
        flash("Sponsor dah dikemaskini.")
        return redirect(url_for("home"))
    return render_template_string(HTML, page="sponsor_edit", sponsor=sponsor)

@app.route("/sponsor/padam/<int:sponsor_id>", methods=["GET", "POST"])
def sponsor_padam(sponsor_id):
    sponsor = find_sponsor(sponsor_id)
    if not sponsor:
        flash("Sponsor tak jumpa.")
        return redirect(url_for("home"))
    if request.method == "POST":
        if not ADMIN_PASSWORD or request.form.get("password", "") != ADMIN_PASSWORD:
            flash("Password salah! Tak boleh padam.")
            return redirect(url_for("sponsor_padam", sponsor_id=sponsor_id))
        SPONSORS.remove(sponsor)
        flash("Sponsor dah dipadam.")
        return redirect(url_for("home"))
    return render_template_string(HTML, page="sponsor_padam", sponsor=sponsor)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
