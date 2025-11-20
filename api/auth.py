# api/auth.py
from flask import Blueprint, request, jsonify, session, current_app

auth_bp = Blueprint("auth_api", __name__)

@auth_bp.route("/admin/login", methods=["POST"])
def admin_login():
    """
    Simple admin login endpoint.
    Expects JSON body: { "password": "<password>" }
    If password matches configured ADMIN_PASS (default 'admin'), sets session flag and returns ok.
    """
    data = request.get_json() or {}
    pw = data.get("password", "")

    # Retrieve password dynamically from app config (within context)
    admin_pass = current_app.config.get("ADMIN_PASS", "admin")

    if pw == admin_pass:
        session["is_admin"] = True
        return jsonify({"ok": True, "msg": "Logged in"})
    else:
        return jsonify({"ok": False, "msg": "Invalid password"}), 401


@auth_bp.route("/admin/logout", methods=["POST"])
def admin_logout():
    """Clears admin session"""
    session.pop("is_admin", None)
    return jsonify({"ok": True, "msg": "Logged out"})
