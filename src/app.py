"""
This module takes care of starting the API Server, Loading the DB and Adding the endpoints
"""
import os
from flask import Flask, request, jsonify, url_for
from flask_migrate import Migrate
from flask_swagger import swagger
from flask_cors import CORS
from flask_bcrypt import Bcrypt

from utils import APIException, generate_sitemap
from admin import setup_admin
from models import db, User, Workshop, Employee



app = Flask(__name__)
app.url_map.strict_slashes = False

bcrypt = Bcrypt(app)

db_url = os.getenv("DATABASE_URL")

if db_url is not None:
    app.config["SQLALCHEMY_DATABASE_URI"] = db_url.replace("postgres://", "postgresql://")
else:
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

MIGRATE = Migrate(app, db)
db.init_app(app)
CORS(app)
setup_admin(app)


# Handle/serialize errors like a JSON object
@app.errorhandler(APIException)
def handle_invalid_usage(error):
    return jsonify(error.to_dict()), error.status_code


# Generate sitemap with all your endpoints
@app.route("/")
def sitemap():
    return generate_sitemap(app)


@app.route("/user", methods=["GET"])
def handle_hello():
    response_body = {
        "msg": "Hello, this is your GET /user response"
    }

    return jsonify(response_body), 200


##-----------------WORKSHOP ENDPOINTS-------------------------


@app.route("/api/workshops", methods=["POST"])
def create_workshop():
    data = request.get_json() or {}

    company_name = data.get("company_name")
    cif = data.get("cif")
    phone = data.get("phone")
    email = data.get("email")
    password = data.get("password")
    address = data.get("address")
    city = data.get("city")
    postal_code = data.get("postal_code")

    if not company_name or not cif or not phone or not email or not password:
        return jsonify({
            "message": "company_name, cif, phone, email and password are required"
        }), 400

    existing_workshop = Workshop.query.filter(
        (Workshop.email == email) | (Workshop.cif == cif)
    ).first()

    if existing_workshop:
        return jsonify({
            "message": "A workshop with this email or CIF already exists"
        }), 409

    password_hash = bcrypt.generate_password_hash(password).decode("utf-8")

    new_workshop = Workshop(
        company_name=company_name,
        cif=cif,
        phone=phone,
        email=email,
        password_hash=password_hash,
        address=address,
        city=city,
        postal_code=postal_code
    )

    db.session.add(new_workshop)
    db.session.commit()

    return jsonify({
        "message": "Workshop created successfully",
        "workshop": new_workshop.serialize()
    }), 201


@app.route("/api/workshops/login", methods=["POST"])
def login_workshop():
    data = request.get_json() or {}

    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({
            "message": "email and password are required"
        }), 400

    workshop = Workshop.query.filter_by(email=email).first()

    if not workshop:
        return jsonify({
            "message": "Invalid email or password"
        }), 401

    if not workshop.is_active:
        return jsonify({
            "message": "This workshop account is inactive"
        }), 403

    is_valid_password = bcrypt.check_password_hash(workshop.password_hash, password)

    if not is_valid_password:
        return jsonify({
            "message": "Invalid email or password"
        }), 401

    return jsonify({
        "message": "Workshop login successful",
        "workshop": workshop.serialize()
    }), 200


@app.route("/api/workshops/<int:workshop_id>/dashboard", methods=["GET"])
def get_workshop_dashboard(workshop_id):
    workshop = db.session.get(Workshop, workshop_id)

    if not workshop:
        return jsonify({
            "message": "Workshop not found"
        }), 404

    employees = Employee.query.filter_by(workshop_id=workshop_id).all()

    total_coordinators = 0
    total_mechanics = 0

    for employee in employees:
        if employee.role == "coordinador":
            total_coordinators += 1

        if employee.role == "mecanico":
            total_mechanics += 1

    return jsonify({
        "workshop": workshop.serialize(),
        "summary": {
            "total_employees": len(employees),
            "total_coordinators": total_coordinators,
            "total_mechanics": total_mechanics
        }
    }), 200


##--------------EMPLOYEE ENDPOINTS------------------------
 


@app.route("/api/workshops/<int:workshop_id>/employees", methods=["GET"])
def get_workshop_employees(workshop_id):
    workshop = db.session.get(Workshop, workshop_id)

    if not workshop:
        return jsonify({
            "message": "Workshop not found"
        }), 404

    employees = Employee.query.filter_by(workshop_id=workshop_id).all()

    return jsonify({
        "workshop": workshop.serialize(),
        "employees": [employee.serialize() for employee in employees]
    }), 200


@app.route("/api/workshops/<int:workshop_id>/employees", methods=["POST"])
def create_employee(workshop_id):
    data = request.get_json() or {}

    workshop = db.session.get(Workshop, workshop_id)

    if not workshop:
        return jsonify({
            "message": "Workshop not found"
        }), 404

    first_name = data.get("first_name")
    last_name = data.get("last_name")
    dni = data.get("dni")
    phone = data.get("phone")
    email = data.get("email")
    password = data.get("password")
    role = data.get("role")

    allowed_roles = ["coordinador", "mecanico"]

    if role not in allowed_roles:
        return jsonify({
            "message": "Role must be coordinador or mecanico"
        }), 400

    if not first_name or not last_name or not phone or not email or not password:
        return jsonify({
            "message": "first_name, last_name, phone, email and password are required"
        }), 400

    existing_employee_email = Employee.query.filter_by(email=email).first()

    if existing_employee_email:
        return jsonify({
            "message": "An employee with this email already exists"
        }), 409

    if dni:
        existing_employee_dni = Employee.query.filter_by(dni=dni).first()

        if existing_employee_dni:
            return jsonify({
                "message": "An employee with this DNI already exists"
            }), 409

    password_hash = bcrypt.generate_password_hash(password).decode("utf-8")

    new_employee = Employee(
        first_name=first_name,
        last_name=last_name,
        dni=dni,
        phone=phone,
        email=email,
        password_hash=password_hash,
        role=role,
        workshop_id=workshop_id
    )

    db.session.add(new_employee)
    db.session.commit()

    return jsonify({
        "message": "Employee created successfully",
        "employee": new_employee.serialize()
    }), 201


@app.route("/api/workshops/<int:workshop_id>/employees/<int:employee_id>", methods=["GET"])
def get_employee_detail(workshop_id, employee_id):
    workshop = db.session.get(Workshop, workshop_id)

    if not workshop:
        return jsonify({
            "message": "Workshop not found"
        }), 404

    employee = Employee.query.filter_by(
        id=employee_id,
        workshop_id=workshop_id
    ).first()

    if not employee:
        return jsonify({
            "message": "Employee not found in this workshop"
        }), 404

    return jsonify({
        "employee": employee.serialize()
    }), 200


@app.route("/api/employees/login", methods=["POST"])
def login_employee():
    data = request.get_json() or {}

    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({
            "message": "email and password are required"
        }), 400

    employee = Employee.query.filter_by(email=email).first()

    if not employee:
        return jsonify({
            "message": "Invalid email or password"
        }), 401

    if not employee.is_active:
        return jsonify({
            "message": "This employee account is inactive"
        }), 403

    is_valid_password = bcrypt.check_password_hash(employee.password_hash, password)

    if not is_valid_password:
        return jsonify({
            "message": "Invalid email or password"
        }), 401

    return jsonify({
        "message": "Employee login successful",
        "employee": employee.serialize()
    }), 200


#####------------------------------------------------------------
if __name__ == "__main__":
    PORT = int(os.environ.get("PORT", 3000))
    app.run(host="0.0.0.0", port=PORT, debug=False)