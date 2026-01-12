from flask import Flask, jsonify, Response
from flask_cors import CORS
import os
import csv
import json

from routes.auth import auth_bp


def create_app():
    app = Flask(__name__)
    CORS(app)

    app.register_blueprint(auth_bp, url_prefix="/auth")

    # -----------------------------
    # ROOT CHECK
    # -----------------------------
    @app.route("/", methods=["GET"])
    def home():
        return jsonify({
            "success": True,
            "status": "SafeScape backend running"
        })

    # -----------------------------
    # USERS CSV VIEW (DEBUG / THUNDER)
    # -----------------------------
    @app.route("/users", methods=["GET"])
    def get_users():
        users = []

        base_dir = os.path.dirname(os.path.abspath(__file__))
        csv_path = os.path.join(base_dir, "data", "users.csv")

        if not os.path.exists(csv_path):
            return jsonify({
                "success": False,
                "message": "users.csv not found",
                "path_checked": csv_path
            }), 404

        try:
            with open(csv_path, newline="", encoding="latin-1") as f:
                reader = csv.DictReader(f)

                for row in reader:
                    # 🔥 CRITICAL FIX: remove invalid None keys
                    if None in row:
                        row.pop(None)

                    users.append(row)

            # 🔥 Disable key sorting to avoid None/string comparison
            return Response(
                json.dumps({
                    "success": True,
                    "count": len(users),
                    "users": users
                }, sort_keys=False),
                mimetype="application/json"
            )

        except Exception as e:
            return jsonify({
                "success": False,
                "error": str(e)
            }), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )

