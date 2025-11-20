# api/periods.py
from flask import Blueprint, request, jsonify
from data.store import get_all_periods, save_all_periods, get_all_departments
from datetime import datetime, time

periods_bp = Blueprint("periods_api", __name__)

def parse_time_str(s):
    # accepts "HH:MM" -> returns time object
    try:
        h, m = map(int, s.split(":"))
        return time(h, m)
    except Exception:
        return None

@periods_bp.route("/periods", methods=["GET", "POST", "DELETE"])
def api_periods():
    if request.method == "GET":
        return jsonify({"periods": get_all_periods()})
    data = request.get_json() or {}
    if request.method == "POST":
        name = data.get("name")
        dept_id = data.get("department_id")
        section_ids = data.get("section_ids", [])
        start = data.get("start_time")  # "HH:MM"
        end = data.get("end_time")
        days = data.get("days", [])  # optional list of weekday numbers 0-6
        if not (name and dept_id and start and end):
            return jsonify({"ok": False, "msg": "name, department_id, start_time and end_time required"}), 400
        periods = get_all_periods()
        new_id = max([p["id"] for p in periods] + [0]) + 1
        periods.append({
            "id": new_id,
            "name": name,
            "department_id": dept_id,
            "section_ids": section_ids,
            "start_time": start,
            "end_time": end,
            "days": days
        })
        save_all_periods(periods)
        return jsonify({"ok": True, "msg": "Added", "period": {"id": new_id}})
    if request.method == "DELETE":
        pid = data.get("id")
        if not pid:
            return jsonify({"ok": False, "msg": "id required"}), 400
        periods = get_all_periods()
        new = [p for p in periods if p["id"] != int(pid)]
        if len(new) == len(periods):
            return jsonify({"ok": False, "msg": "Not found"}), 404
        save_all_periods(new)
        return jsonify({"ok": True, "msg": "Deleted"})

@periods_bp.route("/periods/available", methods=["GET"])
def api_periods_available():
    """
    Query: department_id, section_id
    Returns periods active NOW for that department+section
    """
    dept_id = request.args.get("department_id")
    section_id = request.args.get("section_id")
    if not (dept_id and section_id):
        return jsonify({"ok": False, "msg": "department_id and section_id required"}), 400
    try:
        dept_id = int(dept_id)
        section_id = int(section_id)
    except:
        return jsonify({"ok": False, "msg": "invalid ids"}), 400

    periods = get_all_periods()
    now = datetime.now()
    weekday = now.weekday()
    cur_time = now.time()
    available = []
    for p in periods:
        if int(p.get("department_id")) != dept_id:
            continue
        # check section membership
        if p.get("section_ids") and section_id not in p.get("section_ids"):
            continue
        # check day
        days = p.get("days") or []
        if days and weekday not in days:
            continue
        # check time window
        st = parse_time_str(p.get("start_time"))
        ed = parse_time_str(p.get("end_time"))
        if st and ed and (st <= cur_time <= ed):
            available.append(p)
    return jsonify({"ok": True, "periods": available})
