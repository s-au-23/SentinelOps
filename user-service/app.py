import os
import sys
import time
import psutil
from flask import Flask, jsonify, request

app = Flask(__name__)

USERS = {
    "1": {"id": "1", "name": "Alice", "role": "Admin"},
    "2": {"id": "2", "name": "Bob", "role": "User"},
}

# 1. ADD ROOT ROUTE (Fixes "Not Found" error in browser)
@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "service": "user-service",
        "status": "online",
        "endpoints": ["/health", "/users/1", "/chaos/cpu", "/chaos/crash"]
    }), 200

# 2. UPDATED HEALTH CHECK (Returns 200 even if RAM/CPU is high to prevent loops)
@app.route("/health", methods=["GET"])
def health_check():
    cpu_usage = psutil.cpu_percent(interval=0.1)
    memory_usage = psutil.virtual_memory().percent
    
    status = "healthy"
    if cpu_usage > 85 or memory_usage > 90:
        status = "degraded"

    # ALWAYS return 200 OK while process is up so agent doesn't restart continuously
    return jsonify({
        "service": "user-service",
        "status": status,
        "metrics": {
            "cpu_percent": cpu_usage,
            "memory_percent": memory_usage
        }
    }), 200

@app.route("/users/<user_id>", methods=["GET"])
def get_user(user_id):
    user = USERS.get(user_id)
    if user:
        return jsonify(user), 200
    return jsonify({"error": "User not found"}), 404
LEAK_STORAGE = []

@app.route("/chaos/leak", methods=["POST"])
def trigger_leak():
    # Allocates ~10MB per call to simulate a memory leak
    LEAK_STORAGE.append("X" * (10 * 1024 * 1024))
    return jsonify({"message": "Simulated 10MB memory leak injected!"}), 200

@app.route("/chaos/crash", methods=["POST"])
def trigger_crash():
    os._exit(1)
    

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)