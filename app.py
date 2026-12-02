import os
import datetime
import jwt
from dotenv import load_dotenv
from flask import (
    Flask, render_template, redirect, url_for,
    flash, session, request, jsonify
)
from werkzeug.security import generate_password_hash, check_password_hash
from forms import LoginForm, PemesananForm, ProdukForm
from decorators import login_required, role_required, jwt_required

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "fallback-secret-key")
JWT_SECRET = os.getenv("JWT_SECRET_KEY", "fallback-jwt-secret")

# Akun pengguna dengan password ter-hash (2 peran: admin & pelanggan)
USERS_DB = {
    os.getenv("ADMIN_USER", "admin_toko"): {
        "id": 1,
        "password_hash": generate_password_hash(os.getenv("ADMIN_PASS", "Admin123!")),
        "role": "admin"
    },
    os.getenv("CUSTOMER_USER", "pelanggan01"): {
        "id": 2,
        "password_hash": generate_password_hash(os.getenv("CUSTOMER_PASS", "Pelanggan123!")),
        "role": "pelanggan"
    }
}

daftar_pesanan = []
daftar_produk = [
    {"nama": "Kopi Susu Gula Aren", "kategori": "minuman", "harga": 18000, "stok": 25, "deskripsi": "Espresso dengan susu segar dan gula aren."},
    {"nama": "Roti Bakar Cokelat", "kategori": "makanan", "harga": 15000, "stok": 10, "deskripsi": "Roti panggang renyah dengan selai cokelat lumer."}
]

# ==================== ROUTE AUTENTIKASI WEB ====================

@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("admin" if session.get("role") == "admin" else "pesan"))

    form = LoginForm()
    if form.validate_on_submit():
        uname = form.username.data.strip()
        pwd = form.password.data
        user = USERS_DB.get(uname)

        if user and check_password_hash(user["password_hash"], pwd):
            session["user_id"] = user["id"]
            session["username"] = uname
            session["role"] = user["role"]
            flash(f"Login berhasil sebagai {uname} ({user['role']}).", "success")
            return redirect(url_for("admin" if user["role"] == "admin" else "pesan"))

        flash("Username atau password salah!", "danger")

    return render_template("login.html", form=form)


@app.route("/logout")
@login_required
def logout():
    session.clear()
    flash("Anda telah logout.", "info")
    return redirect(url_for("login"))


# ==================== ROUTE HALAMAN WEB ====================

@app.route("/", methods=["GET", "POST"])
@login_required
def pesan():
    form = PemesananForm()
    if form.validate_on_submit():
        daftar_pesanan.append({
            "nama_pemesan": form.nama_pemesan.data,
            "email": form.email.data,
            "produk": dict(form.produk.choices).get(form.produk.data),
            "jumlah": form.jumlah.data,
            "catatan": form.catatan.data or "-"
        })
        flash(f"Pesanan atas nama {form.nama_pemesan.data} berhasil dikirim!", "success")
        return redirect(url_for("pesan"))

    return render_template("pesan.html", form=form, daftar_pesanan=daftar_pesanan)


@app.route("/admin", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin():
    form = ProdukForm()
    if form.validate_on_submit():
        daftar_produk.append({
            "nama": form.nama.data,
            "kategori": form.kategori.data,
            "harga": form.harga.data,
            "stok": form.stok.data,
            "deskripsi": form.deskripsi.data or "-"
        })
        flash(f"Produk '{form.nama.data}' berhasil ditambahkan!", "success")
        return redirect(url_for("admin"))

    return render_template("admin.html", form=form, daftar_produk=daftar_produk)


# ==================== ENDPOINT API DENGAN JWT ====================

@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    uname = data.get("username", "")
    pwd = data.get("password", "")
    user = USERS_DB.get(uname)

    if not user or not check_password_hash(user["password_hash"], pwd):
        return jsonify({"status": "error", "pesan": "Kredensial API tidak valid"}), 401

    payload = {
        "sub": uname,
        "role": user["role"],
        "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=2)
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
    return jsonify({"status": "success", "access_token": token})


@app.route("/api/produk", methods=["GET"])
@jwt_required
def api_produk():
    return jsonify({
        "status": "success",
        "pengakses": request.jwt_user["sub"],
        "role": request.jwt_user["role"],
        "data": daftar_produk
    })


if __name__ == "__main__":
    app.run(debug=False)