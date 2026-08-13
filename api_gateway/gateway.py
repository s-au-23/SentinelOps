from flask import Flask, jsonify, request
import requests
from circuit_breaker import CircuitBreaker

app = Flask(__name__)

# Map target paths to service base URLs
SERVICE_MAP = {
    "users": "http://127.0.0.1:5001",
    "products": "http://127.0.0.1:5002",
    "orders": "http://127.0.0.1:5003"
}

# One circuit breaker per service
breakers = {service: CircuitBreaker() for service in SERVICE_MAP}

@app.route("/api/v1/<service_name>", methods=["GET"])
def proxy_request(service_name):
    if service_name not in SERVICE_MAP:
        return jsonify({"error": "Unknown service endpoint"}), 404

    target_url = SERVICE_MAP[service_name]
    breaker = breakers[service_name]

    if not breaker.allow_request():
        return jsonify({
            "status": "FALLBACK",
            "message": f"Circuit Breaker is OPEN for '{service_name}'. Service temporarily isolated to prevent system degradation.",
            "data": []
        }), 503

    try:
        resp = requests.get(f"{target_url}/health", timeout=1.5)
        if resp.status_code == 200:
            breaker.record_success()
            return jsonify({
                "status": "SUCCESS",
                "circuit_state": breaker.state,
                "data": resp.json()
            }), 200
        else:
            breaker.record_failure()
            return jsonify({"error": "Service returned error code"}), resp.status_code
    except Exception:
        breaker.record_failure()
        return jsonify({
            "status": "FALLBACK",
            "circuit_state": breaker.state,
            "message": f"Service '{service_name}' unreachable. Request served by Gateway fallback handler."
        }), 503

@app.route("/api/v1/gateway/status", methods=["GET"])
def gateway_status():
    status = {svc: cb.state for svc, cb in breakers.items()}
    return jsonify({"gateway_status": "ONLINE", "circuit_states": status}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)