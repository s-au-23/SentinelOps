import os
import requests
import psutil
from flask import Flask, jsonify, request

app = Flask(__name__)

USER_SERVICE_URL = "http://127.0.0.1:5001/users"
PRODUCT_SERVICE_URL = "http://127.0.0.1:5002/products"

@app.route("/", methods=["GET"])
def home():
    return jsonify({"service": "order-service", "status": "online"}), 200

@app.route("/health", methods=["GET"])
def health_check():
    cpu_usage = psutil.cpu_percent(interval=0.1)
    memory_usage = psutil.virtual_memory().percent
    
    return jsonify({
        "service": "order-service",
        "status": "healthy" if cpu_usage < 85 and memory_usage < 90 else "degraded",
        "metrics": {"cpu_percent": cpu_usage, "memory_percent": memory_usage}
    }), 200

@app.route("/orders", methods=["POST"])
def create_order():
    data = request.json or {}
    user_id = data.get("user_id")
    product_id = data.get("product_id")

    # Verify User via User Service
    try:
        u_res = requests.get(f"{USER_SERVICE_URL}/{user_id}", timeout=2)
        if u_res.status_code != 200:
            return jsonify({"error": "Invalid User"}), 400
    except requests.exceptions.RequestException:
        return jsonify({"error": "User Service unavailable"}), 503

    # Verify Product via Product Service
    try:
        p_res = requests.get(f"{PRODUCT_SERVICE_URL}/{product_id}", timeout=2)
        if p_res.status_code != 200:
            return jsonify({"error": "Invalid Product"}), 400
    except requests.exceptions.RequestException:
        return jsonify({"error": "Product Service unavailable"}), 503

    return jsonify({
        "order_id": "9901",
        "user": u_res.json()["name"],
        "product": p_res.json()["name"],
        "status": "SUCCESS"
    }), 201

@app.route("/chaos/crash", methods=["POST"])
def trigger_crash():
    os._exit(1)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5003)