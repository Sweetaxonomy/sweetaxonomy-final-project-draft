"""
This module takes care of starting the API Server, Loading the DB and Adding the endpoints
"""
import os
from flask import Flask, request, jsonify ##
from flask_migrate import Migrate
from flask_cors import CORS ##
from flask_bcrypt import Bcrypt 

from utils import APIException, generate_sitemap
from admin import setup_admin
from models import db, Workshop, Employee


# ---------------- APP CONFIG ----------------

app = Flask(__name__)  

# /api/workshop 
# /api/workshop/

# Esto permite que /api/workshops y /api/workshops/ funcionen igual
app.url_map.strict_slashes = False

# Bcrypt sirve para encriptar contraseñas
bcrypt = Bcrypt(app)

# Esto venía del template/base de 4Geeks.
# Si existe una DATABASE_URL externa, la usa.
# Si no existe, usa sqlite local.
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
#######-------------------------------------------------------------------------------------

@app.errorhandler(APIException)
def handle_invalid_usage(error):
    return jsonify(error.to_dict()), error.status_code


@app.route("/")
def sitemap():
    return generate_sitemap(app)


# ---------------- WORKSHOP ENDPOINTS ----------------


@app.route("/api/workshops", methods=["POST"])
def create_workshop():
    """
    This endpoint creates a workshop and its first employee.

    Important:
    The workshop does NOT have a password.
    The first employee is created with role "gerente".
    This gerente is the person who will login later.
    """

    data = request.get_json() or {}

    company_name = data.get("company_name")
    cif = data.get("cif")
    phone = data.get("phone")
    email = data.get("email")
    address = data.get("address")
    city = data.get("city")
    postal_code = data.get("postal_code")

    manager_first_name = data.get("manager_first_name")
    manager_last_name = data.get("manager_last_name")
    manager_dni = data.get("manager_dni")
    manager_phone = data.get("manager_phone")
    manager_email = data.get("manager_email")
    manager_password = data.get("manager_password")

  
    if not company_name or not cif or not phone or not email:
        return jsonify({
            "message": "company_name, cif, phone and email are required"
        }), 400

   
    if not manager_first_name or not manager_last_name or not manager_phone or not manager_email or not manager_password:
        return jsonify({
            "message": "manager_first_name, manager_last_name, manager_phone, manager_email and manager_password are required"
        }), 400

    
    existing_workshop = Workshop.query.filter(
        (Workshop.email == email) | (Workshop.cif == cif)
    ).first()

    if existing_workshop:
        return jsonify({
            "message": "A workshop with this email or CIF already exists"
        }), 409

    existing_employee_email = Employee.query.filter_by(email=manager_email).first()

    if existing_employee_email:
        return jsonify({
            "message": "An employee with this email already exists"
        }), 409

    if manager_dni:
        existing_employee_dni = Employee.query.filter_by(dni=manager_dni).first()

        if existing_employee_dni:
            return jsonify({
                "message": "An employee with this DNI already exists"
            }), 409

   
    new_workshop = Workshop(
        company_name=company_name,
        cif=cif,
        phone=phone,
        email=email,
        address=address,
        city=city,
        postal_code=postal_code
    )

    db.session.add(new_workshop)
    db.session.flush()

    password_hash = bcrypt.generate_password_hash(manager_password).decode("utf-8")

    manager = Employee(
        first_name=manager_first_name,
        last_name=manager_last_name,
        dni=manager_dni,
        phone=manager_phone,
        email=manager_email,
        password_hash=password_hash,
        role="gerente",
        workshop_id=new_workshop.id
    )

    db.session.add(manager)
    db.session.commit()

    return jsonify({
        "message": "Workshop and manager created successfully",
        "workshop": new_workshop.serialize(),
        "manager": manager.serialize()
    }), 201


# ---------------- EMPLOYEE ENDPOINTS ----------------


@app.route("/api/workshops/<int:workshop_id>/employees", methods=["GET"])
def get_workshop_employees(workshop_id):
    """
    This endpoint returns all employees from one workshop.
    It is useful to check if employees were created correctly.
    """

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
    """
    This endpoint creates an employee inside a specific workshop.

    Example:
    POST /api/workshops/1/employees

    That means:
    Create an employee for workshop with id 1.
    """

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

    allowed_roles = ["gerente", "coordinador", "mecanico", "administrador"]

    if role not in allowed_roles:
        return jsonify({
            "message": "Role must be gerente, coordinador, mecanico or administrador"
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
    """
    This endpoint returns one employee from one specific workshop.
    It prevents getting an employee from another workshop.
    """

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
    """
    This endpoint logs in an employee.

    Important:
    Workshops do not login.
    Employees login.
    The gerente is also an employee.
    """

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


# ---------------- RUN SERVER ----------------

if __name__ == "__main__":
    PORT = int(os.environ.get("PORT", 3000))
    app.run(host="0.0.0.0", port=PORT, debug=False)