import csv
import os
from flask import Blueprint, request, jsonify

auth_bp = Blueprint("auth", __name__)

DATA_PATH = os.path.join("data", "users.csv")


def read_users():
    users = []
    if not os.path.exists(DATA_PATH):
        return users

    with open(DATA_PATH, mode="r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            users.append(row)
    return users


def write_user(user):
    file_exists = os.path.exists(DATA_PATH)

    with open(DATA_PATH, mode="a", newline="", encoding="utf-8") as file:
        fieldnames = ["id", "name", "email", "password"]
        writer = csv.DictWriter(file, fieldnames=fieldnames)

        if not file_exists or os.stat(DATA_PATH).st_size == 0:
            writer.writeheader()

        writer.writerow(user)


@auth_bp.route("/signup", methods=["POST"])
def signup():
    data = request.json

    name = data.get("name")
    email = data.get("email")
    password = data.get("password")

    if not name or not email or not password:
        return jsonify({"error": "All fields are required"}), 400

    users = read_users()

    for user in users:
        if user["email"] == email:
            return jsonify({"error": "Email already registered"}), 409

    new_user = {
        "id": str(len(users) + 1),
        "name": name,
        "email": email,
        "password": password
    }

    write_user(new_user)

    return jsonify({
        "message": "Signup successful",
        "user": {
            "id": new_user["id"],
            "name": name,
            "email": email
        }
    }), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.json

    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({"error": "Email and password required"}), 400

    users = read_users()

    for user in users:
        if user["email"] == email and user["password"] == password:
            return jsonify({
                "message": "Login successful",
                "user": {
                    "id": user["id"],
                    "name": user["name"],
                    "email": user["email"]
                }
            }), 200

    return jsonify({"error": "Invalid email or password"}), 401


