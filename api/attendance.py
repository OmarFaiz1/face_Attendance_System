# api/attendance.py
from flask import Blueprint, request, jsonify, current_app, send_file
from data.store import get_all_periods, get_all_students, get_config
from utils_1 import base64_to_pil, read_attendance, append_attendance, attendance_filename, delete_attendance_row
from datetime import datetime, timedelta
import glob
import pandas as pd
import os

attendance_bp = Blueprint("attendance_api", __name__)

@attendance_bp.route("/mark/identify", methods=["POST"])
def api_mark_identify():
    """
    Accepts { "image": "<dataURL>" }
    Returns best candidate student_id and metadata or not recognized.
    """
    data = request.get_json() or {}
    image = data.get("image")
    if not image:
        return jsonify({"ok": False, "msg": "image required"}), 400
    try:
        pil = base64_to_pil(image)
    except Exception:
        return jsonify({"ok": False, "msg": "Invalid image"}), 400
    FR = current_app.config['FR']
    cfg = get_config()
    threshold = cfg.get("match_threshold", 0.8)
    student_id, dist, status = FR.match(pil, threshold)
    if student_id is None:
        return jsonify({"ok": False, "msg": "Face not recognized"})
    # return basic student metadata
    students = get_all_students()
    student = next((s for s in students if s["id"] == student_id), None)
    return jsonify({
        "ok": True,
        "student_id": student_id,
        "distance": dist,
        "student": student
    })

def student_recent_marks(student_id, window_minutes):
    # scan attendance folder for any marks in last window
    cutoff = datetime.now() - timedelta(minutes=window_minutes)
    cutoff_ms = int(cutoff.timestamp() * 1000)
    found = []
    for f in glob.glob("attendance/*.csv"):
        try:
            df = pd.read_csv(f)
            recs = df[df['StudentID'] == student_id].to_dict(orient="records")
            for r in recs:
                if int(r.get("Timestamp_ms", 0)) >= cutoff_ms:
                    found.append(r)
        except Exception:
            continue
    return found

def student_has_marked_period_today(student_id, period_id):
    fname = attendance_filename(period_id, None)
    if not os.path.exists(fname):
        return False
    df = pd.read_csv(fname)
    df = df[df['StudentID'] == student_id]
    return not df.empty

def period_by_id(period_id):
    periods = get_all_periods()
    for p in periods:
        if p["id"] == int(period_id):
            return p
    return None

@attendance_bp.route("/mark", methods=["POST"])
def api_mark():
    """
    Final mark endpoint.
    Body: { "student_id": "...", "period_id": 2, "section_id": 1, "image": "<optional dataURL>" }
    """
    data = request.get_json() or {}
    student_id = data.get("student_id")
    period_id = data.get("period_id")
    section_id = data.get("section_id")
    image = data.get("image")

    if not (student_id and period_id and section_id):
        return jsonify({"ok": False, "msg": "student_id, period_id and section_id required"}), 400

    # validate student exists and belongs to department
    students = get_all_students()
    student = next((s for s in students if s["id"] == student_id), None)
    if not student:
        return jsonify({"ok": False, "msg": "Student not found"}), 404

    # validate period exists and active now for that student's dept & section
    p = period_by_id(period_id)
    if not p:
        return jsonify({"ok": False, "msg": "Period not found"}), 404

    # check that period matches student's department
    if int(p.get("department_id")) != int(student.get("department_id")):
        return jsonify({"ok": False, "msg": "Period does not belong to student's department"}), 400

    # check section membership
    if p.get("section_ids") and int(section_id) not in p.get("section_ids"):
        return jsonify({"ok": False, "msg": "Section not allowed for this period"}), 400

    # check time window (use server time)
    from api.periods import parse_time_str
    now = datetime.now()
    weekday = now.weekday()
    days = p.get("days") or []
    if days and weekday not in days:
        return jsonify({"ok": False, "msg": "Period not active today"}), 400
    st = parse_time_str(p.get("start_time"))
    ed = parse_time_str(p.get("end_time"))
    if not (st and ed and (st <= now.time() <= ed)):
        return jsonify({"ok": False, "msg": "Period not active at this time"}), 400

    # check if already marked for this period today
    if student_has_marked_period_today(student_id, period_id):
        return jsonify({"ok": False, "msg": "Already marked for this period today"}), 400

    # check cooldown (global)
    cfg = get_config()
    cooldown = cfg.get("cooldown_minutes", 90)
    recent = student_recent_marks(student_id, cooldown)
    if recent:
        # return message describing last mark time
        last = max(recent, key=lambda r: int(r.get("Timestamp_ms", 0)))
        t = datetime.fromtimestamp(int(last['Timestamp_ms'])/1000.0).strftime("%Y-%m-%d %H:%M:%S")
        return jsonify({"ok": False, "msg": f"Cooldown active. Last mark at {t}"}), 400

    # all checks passed -> append attendance
    ok, msg = append_attendance(period_id, student_id, student.get("name"))
    if ok:
        return jsonify({"ok": True, "msg": msg, "student": student})
    else:
        return jsonify({"ok": False, "msg": msg}), 500

@attendance_bp.route("/mark_manual", methods=["POST"])
def api_mark_manual():
    data = request.get_json() or {}
    student_id = data.get("student_id") or data.get("name")
    period_id = data.get("period")
    section_id = data.get("section")
    if not (student_id and period_id):
        return jsonify({"ok": False, "msg": "student_id and period required"}), 400
    # reuse same check pipeline as api_mark
    req = {"student_id": student_id, "period_id": period_id, "section_id": section_id}
    # delegate to api_mark by calling function directly
    with current_app.test_request_context(json=req):
        return api_mark()

@attendance_bp.route("/get_attendance", methods=["GET"])
def api_get_attendance():
    period = int(request.args.get("period", 1))
    date_str = request.args.get("date", None)
    df = read_attendance(period, date_str)
    recs = df.to_dict(orient="records")
    return jsonify({"ok": True, "records": recs})

@attendance_bp.route("/delete_attendance", methods=["POST"])
def api_delete_attendance():
    data = request.get_json() or {}
    try:
        period = int(data.get("period"))
        timestamp_ms = int(data.get("timestamp_ms"))
        date_str = data.get("date", None)
    except Exception:
        return jsonify({"ok": False, "msg": "period and timestamp_ms required"}), 400
    ok, msg = delete_attendance_row(period, timestamp_ms, date_str)
    return jsonify({"ok": ok, "msg": msg})

@attendance_bp.route("/download", methods=["GET"])
def api_download():
    period = int(request.args.get("period", 1))
    date_str = request.args.get("date", None)
    fname = attendance_filename(period, date_str)
    if not os.path.exists(fname):
        return jsonify({"ok": False, "msg": "File not found"}), 404
    return send_file(fname, as_attachment=True)
