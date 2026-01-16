from flask import Flask, jsonify, request
from flask_cors import CORS
import os

from crimepredictor import CrimeSafetyPredictor
from routes.auth import auth_bp

app = Flask(__name__)
CORS(app)

# ------------------ ML PREDICTOR ------------------
predictor = CrimeSafetyPredictor()

# ------------------ AUTH ROUTES -------------------
app.register_blueprint(auth_bp, url_prefix="/auth")

# ------------------ TEST --------------------------
@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "success": True,
        "message": "SafeScape ML + Flask server running"
    })

# ------------------ LOAD CSV ----------------------
@app.route("/ml/load", methods=["POST"])
def load_csv():
    data = request.get_json()

    if not data or "csv_name" not in data:
        return jsonify({"success": False, "error": "csv_name required"}), 400

    csv_name = data["csv_name"]
    path = os.path.join("data", csv_name)

    if not os.path.exists(path):
        return jsonify({"success": False, "error": "CSV not found"}), 404

    predictor.add_data(path)
    return jsonify({
        "success": True,
        "message": f"{csv_name} loaded successfully"
    })

# ------------------ TRAIN MODEL -------------------
@app.route("/ml/train", methods=["POST"])
def train():
    predictor.train_models()
    return jsonify({
        "success": True,
        "message": "Model trained successfully"
    })

# ------------------ PREDICT (MAIN) ----------------
@app.route("/ml/predict", methods=["GET"])
def ml_predict():
    location = request.args.get("location")

    if not location:
        return jsonify({"success": False, "error": "location required"}), 400

    result = predictor.predict(location)

    if result is None:
        return jsonify({
            "success": False,
            "error": "Location not found in dataset"
        }), 404

    return jsonify({"success": True, "data": result})

# ------------------ PREDICT (ALIAS) ---------------
# keeps /predict working too
@app.route("/predict", methods=["GET"])
def predict_alias():
    return ml_predict()

# ------------------ RUN SERVER --------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)



