import os
import jwt
from functools import wraps
from flask import session, redirect, url_for, flash, request, jsonify

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Silakan login terlebih dahulu untuk mengakses halaman ini.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


def role_required(allowed_role):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                flash("Silakan login terlebih dahulu.", "warning")
                return redirect(url_for("login"))
            if session.get("role") != allowed_role:
                flash(f"Akses ditolak! Halaman ini khusus peran '{allowed_role}'.", "danger")
                return redirect(url_for("pesan"))
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def jwt_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"status": "error", "pesan": "Token Bearer tidak ditemukan"}), 401

        token = auth_header.split(" ", 1)[1].strip()
        try:
            secret = os.getenv("JWT_SECRET_KEY", "default-jwt-secret")
            payload = jwt.decode(token, secret, algorithms=["HS256"])
            request.jwt_user = payload
        except jwt.ExpiredSignatureError:
            return jsonify({"status": "error", "pesan": "Token sudah kedaluwarsa"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"status": "error", "pesan": "Token tidak valid"}), 401

        return fn(*args, **kwargs)
    return wrapper