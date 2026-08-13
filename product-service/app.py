import os
import time
import psutil
from flask import Flask, jsonify

app = Flask(__name__)

PRODUCTS = {
    "101": {"id": "101", "name": "Laptop", "price": 1200, "stock": 15},
    "102": {"id": "102", "name": "Phone", "price": 800, "stock": 30}
}

@app.route("/", methods=["GET"])
def home():
    return jsonify({"service": "product-service", "status": "online"}), 200

@app.route("/health", methods=["GET"])
def health_check():
    cpu_usage = psutil.cpu_percent(interval=0.1)
    memory_usage = psutil.virtual_memory().percent
    
    return jsonify({
        "service": "product-service",
        "status": "healthy" if cpu_usage < 85 and memory_usage < 90 else "degraded",
        "metrics": {"cpu_percent": cpu_usage, "memory_percent": memory_usage}
    }), 200

@app.route("/products/<product_id>", methods=["GET"])
def get_product(product_id):
    product = PRODUCTS.get(product_id)
    if product:
        return jsonify(product), 200
    return jsonify({"error": "Product not found"}), 404

@app.route("/chaos/crash", methods=["POST"])
def trigger_crash():
    os._exit(1)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002)