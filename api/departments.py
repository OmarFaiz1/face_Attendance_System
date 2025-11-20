# api/departments.py
from flask import Blueprint, request, jsonify
from data.store import get_all_departments, save_all_departments
from data.store import get_all_students, save_all_students

departments_bp = Blueprint("departments_api", __name__)

@departments_bp.route("/departments", methods=["GET", "POST", "DELETE"])
def api_departments():
    if request.method == "GET":
        return jsonify({"departments": get_all_departments()})
    data = request.get_json() or {}
    if request.method == "POST":
        name = data.get("name")
        if not name:
            return jsonify({"ok": False, "msg": "name required"}), 400
        deps = get_all_departments()
        new_id = max([d["id"] for d in deps] + [0]) + 1
        deps.append({"id": new_id, "name": name, "sections": []})
        save_all_departments(deps)
        return jsonify({"ok": True, "msg": "Added", "department": {"id": new_id, "name": name}})
    if request.method == "DELETE":
        did = data.get("id")
        if not did:
            return jsonify({"ok": False, "msg": "id required"}), 400
        deps = get_all_departments()
        new = [d for d in deps if d["id"] != int(did)]
        if len(new) == len(deps):
            return jsonify({"ok": False, "msg": "Not found"}), 404
        save_all_departments(new)
        # optional: remove students in that department or mark them; we will not delete students automatically
        return jsonify({"ok": True, "msg": "Deleted"})

@departments_bp.route("/sections", methods=["POST", "DELETE"])
def api_sections():
    data = request.get_json() or {}
    if request.method == "POST":
        dept_id = data.get("department_id")
        sec_name = data.get("name")
        if not (dept_id and sec_name):
            return jsonify({"ok": False, "msg": "department_id and name required"}), 400
        deps = get_all_departments()
        for d in deps:
            if d["id"] == int(dept_id):
                d.setdefault("sections", [])
                new_id = max([s.get("id",0) for s in d["sections"]] + [0]) + 1
                d["sections"].append({"id": new_id, "name": sec_name})
                save_all_departments(deps)
                return jsonify({"ok": True, "msg": "Added", "section": {"id": new_id, "name": sec_name}})
        return jsonify({"ok": False, "msg": "Department not found"}), 404
    if request.method == "DELETE":
        dept_id = data.get("department_id")
        sec_id = data.get("id")
        if not (dept_id and sec_id):
            return jsonify({"ok": False, "msg": "department_id and id required"}), 400
        deps = get_all_departments()
        found = False
        for d in deps:
            if d["id"] == int(dept_id):
                d["sections"] = [s for s in d.get("sections", []) if s.get("id") != int(sec_id)]
                found = True
                break
        if not found:
            return jsonify({"ok": False, "msg": "Department not found"}), 404
        save_all_departments(deps)
        return jsonify({"ok": True, "msg": "Deleted section"})
