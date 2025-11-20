# api/students.py
from flask import Blueprint, request, jsonify, current_app
from utils_1 import base64_to_pil
from data.store import get_all_students, save_all_students, find_student_by_id
from datetime import datetime
import uuid

students_bp = Blueprint("students_api", __name__)

@students_bp.route("/enroll", methods=["POST"])
def api_enroll():
    """
    Body: { "images": [dataURL,...], "name": "...", "department_id": 1, "roll": "123", "sections": ["A"] }
    """
    data = request.get_json() or {}
    images = data.get("images", [])
    name = data.get("name", "").strip()
    dept_id = data.get("department_id")
    roll = str(data.get("roll", "")).strip()
    sections = data.get("sections", [])

    if not (images and name and dept_id and roll):
        return jsonify({"ok": False, "msg": "name, department_id, roll and 4 images required"}), 400

    # uniqueness: student_id built as f"{department_id}_{roll}"
    student_id = f"{dept_id}_{roll}"

    # check if roll already taken in department but with different name? then reject
    students = get_all_students()
    for s in students:
        if s["id"] == student_id and s["name"] != name:
            # if existing name same as provided, it's update; else block
            pass

    # convert images to PIL
    pil_images = []
    try:
        for d in images:
            pil_images.append(base64_to_pil(d))
    except Exception as e:
        return jsonify({"ok": False, "msg": f"Bad image data: {e}"}), 400

    FR = current_app.config['FR']
    ok, msg = FR.enroll_multi(pil_images, student_id)
    if not ok:
        return jsonify({"ok": False, "msg": msg})

    # create or update student record
    existing = None
    for s in students:
        if s["id"] == student_id:
            existing = s
            break
    now = datetime.now().isoformat()
    if existing:
        existing["name"] = name
        existing["department_id"] = dept_id
        existing["roll"] = roll
        existing["sections"] = sections
        existing["updated_at"] = now
    else:
        students.append({
            "id": student_id,
            "name": name,
            "department_id": dept_id,
            "roll": roll,
            "sections": sections,
            "created_at": now,
            "updated_at": now
        })
    save_all_students(students)
    return jsonify({"ok": True, "msg": "Enrolled", "student_id": student_id})

@students_bp.route("/students", methods=["GET"])
def api_students():
    students = get_all_students()
    out = []
    FR = current_app.config['FR']
    for s in students:
        imgs = FR.get_student_images(s["id"])
        out.append({
            "id": s["id"],
            "name": s["name"],
            "department_id": s.get("department_id"),
            "roll": s.get("roll"),
            "sections": s.get("sections", []),
            "thumb": imgs[0] if imgs else None
        })
    return jsonify({"students": out})

@students_bp.route("/student_detail", methods=["GET"])
def api_student_detail():
    sid = request.args.get("id") or request.args.get("name")  # allow id param
    if not sid:
        return jsonify({"ok": False, "msg": "id required"}), 400
    student = find_student_by_id(sid)
    if not student:
        return jsonify({"ok": False, "msg": "Student not found"}), 404
    FR = current_app.config['FR']
    imgs = FR.get_student_images(sid)
    # simple attendance history: gather records across periods (attendance files)
    from utils_1 import read_attendance
    attendance = []
    # iterate periods files by scanning attendance folder (simple approach)
    import glob
    import pandas as pd
    for f in glob.glob("attendance/*.csv"):
        try:
            df = pd.read_csv(f)
            recs = df[df['StudentID'] == sid].to_dict(orient="records")
            for r in recs:
                r['source_file'] = f
            attendance.extend(recs)
        except Exception:
            continue
    attendance.sort(key=lambda x: int(x.get("Timestamp_ms", 0)), reverse=True)
    return jsonify({"ok": True, "student": student, "images": imgs, "attendance": attendance})

@students_bp.route("/delete_student", methods=["POST"])
def api_delete_student():
    data = request.get_json() or {}
    sid = data.get("id") or data.get("student_id") or data.get("name")
    if not sid:
        return jsonify({"ok": False, "msg": "student id required"}), 400
    students = get_all_students()
    new = [s for s in students if s["id"] != sid]
    if len(new) == len(students):
        return jsonify({"ok": False, "msg": "Student not found"}), 404
    save_all_students(new)
    # delete from FR
    FR = current_app.config['FR']
    FR.delete_student(sid)
    return jsonify({"ok": True, "msg": f"Removed student {sid}"})
