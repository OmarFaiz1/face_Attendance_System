# app.py
from flask import Flask, render_template, request, jsonify, abort
import os
from face_recog import FaceRecognizer
from backend.Database import Database
from backend.Admin import Admin
from backend.Student import Student
from backend.Attendance import Attendance
from utils import ensure_dirs, base64_to_pil

ensure_dirs()

app = Flask(__name__, template_folder="templates", static_folder="static")
app.secret_key = "dev-secret-change-me"
app.config['ADMIN_PASS'] = "admin"          # Change this in production!

# Initialize OOP Backend
db = Database()
fr = FaceRecognizer()

db.fr = fr

admin = Admin(db, app.config['ADMIN_PASS'])
attendance = Attendance(db)

# Attach to app config for easy access
app.config['DB'] = db
app.config['FR'] = fr
app.config['ADMIN'] = admin
app.config['ATTENDANCE'] = attendance


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/admin")
def admin_page():
    return render_template("admin.html")


# ====================== FACE RECOGNITION ======================
@app.route("/api/recognize", methods=["POST"])
def api_recognize():
    data = request.json
    if not data or 'image' not in data:
        return jsonify({"success": False, "message": "No image"}), 400
    try:
        img = base64_to_pil(data['image'])
        roll, dist, msg = fr.match(img)
        if roll:
            details = db.query("students", {"roll_number": roll}).iloc[0].to_dict()
            result = attendance.mark_attendance(roll)
            return jsonify({
                "success": True, "recognized": True,
                "details": {"name": details["name"], "degree": details["degree"],
                            "section": details["section"], "roll": roll},
                "attendance": result
            })
        else:
            return jsonify({"success": True, "recognized": False, "message": msg or "Not recognized"})
    except Exception as e:
        print("Recognition error:", e)
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/api/enroll", methods=["POST"])
def api_enroll():
    if request.json.get('password') != app.config['ADMIN_PASS']:
        return jsonify({"success": False, "message": "Invalid password"}), 403

    data = request.json
    images = [base64_to_pil(img) for img in data['images']]
    temp_student = Student(db, fr,
                           roll_number=data['roll'],
                           name=data['name'],
                           degree=data['degree'],
                           section=data['section'])
    success, msg = temp_student.enroll(images)
    return jsonify({"success": success, "message": msg})


@app.route("/api/manual_attendance", methods=["POST"])
def api_manual_attendance():
    if request.json.get('password') != app.config['ADMIN_PASS']:
        return jsonify({"success": False, "message": "Invalid password"}), 403
    roll = request.json['roll']
    result = attendance.mark_attendance(roll, force_manual=True)
    return jsonify(result)


@app.route("/api/admin/login", methods=["POST"])
def api_admin_login():
    if request.json.get('password') == app.config['ADMIN_PASS']:
        return jsonify({"success": True})
    return jsonify({"success": False, "message": "Wrong password"}), 403


# ====================== DEGREES ======================
@app.route("/api/admin/degrees", methods=["GET", "POST", "PUT", "DELETE"])
def api_degrees():
    # GET - list all degrees
    if request.method == "GET":
        return jsonify({"degrees": admin.get_degrees()})

    # All other methods require password
    if request.json.get('password') != app.config['ADMIN_PASS']:
        return jsonify({"success": False, "message": "Invalid password"}), 403

    data = request.json

    if request.method == "POST":
        return jsonify(admin.add_degree(data['name']))
    elif request.method == "PUT":
        return jsonify(admin.edit_degree(data['old_name'], data['new_name']))
    elif request.method == "DELETE":
        return jsonify(admin.delete_degree(data['name']))


# ====================== SECTIONS ======================
@app.route("/api/admin/sections", methods=["GET", "POST", "PUT", "DELETE"])
def api_sections():
    if request.method == "GET":
        return jsonify({"sections": admin.get_sections()})

    if request.json.get('password') != app.config['ADMIN_PASS']:
        return jsonify({"success": False, "message": "Invalid password"}), 403

    data = request.json

    if request.method == "POST":
        return jsonify(admin.add_section(data['name']))
    elif request.method == "PUT":
        return jsonify(admin.edit_section(data['old_name'], data['new_name']))
    elif request.method == "DELETE":
        return jsonify(admin.delete_section(data['name']))


# ====================== COURSES ======================
@app.route("/api/admin/courses", methods=["GET", "POST", "PUT", "DELETE"])
def api_courses():
    if request.method == "GET":
        degree = request.args.get('degree')
        section = request.args.get('section')
        if not degree or not section:
            return jsonify({"success": False, "message": "Degree and section required"}), 400
        return jsonify({"courses": admin.get_courses(degree, section)})

    if request.json.get('password') != app.config['ADMIN_PASS']:
        return jsonify({"success": False, "message": "Invalid password"}), 403

    data = request.json
    days = set(data.get("days", []))

    if request.method == "POST":
        return jsonify(admin.add_course(
            degree=data['degree'], section=data['section'],
            course_name=data['course_name'], days=days,
            start_time=data['start_time'], end_time=data['end_time']
        ))
    elif request.method == "PUT":
        return jsonify(admin.edit_course(
            degree=data['degree'], section=data['section'],
            old_course_name=data['old_course_name'],
            new_course_name=data['new_course_name'],
            days=days,
            start_time=data['start_time'], end_time=data['end_time']
        ))
    elif request.method == "DELETE":
        return jsonify(admin.delete_course(
            degree=data['degree'], section=data['section'],
            course_name=data['course_name']
        ))


# ====================== STUDENTS ======================
@app.route("/api/students", methods=["GET"])
def api_get_students():
    df = db.read_csv("students")
    return jsonify({"students": df.to_dict(orient="records")})


@app.route("/api/students", methods=["PUT"])
def api_update_student():
    if request.json.get('password') != app.config['ADMIN_PASS']:
        return jsonify({"success": False, "message": "Invalid password"}), 403
    data = request.json
    result = admin.update_student(
        roll=data['roll'],
        new_name=data.get('name'),
        new_roll=data.get('new_roll'),
        new_degree=data.get('degree'),
        new_section=data.get('section')
    )
    return jsonify(result)


@app.route("/api/students", methods=["DELETE"])
def api_delete_student():
    if request.json.get('password') != app.config['ADMIN_PASS']:
        return jsonify({"success": False, "message": "Invalid password"}), 403
    roll = request.json['roll']
    result = admin.delete_student(roll)
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)