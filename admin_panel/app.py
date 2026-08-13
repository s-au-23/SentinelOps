from flask import Flask, render_template, jsonify, request
import requests
import os

app = Flask(__name__)

SERVICES = {
    "user-service": {"url": "http://127.0.0.1:5001", "chaos_leak": "http://127.0.0.1:5001/chaos/leak"},
    "product-service": {"url": "http://127.0.0.1:5002", "chaos_leak": None},
    "order-service": {"url": "http://127.0.0.1:5003", "chaos_leak": None}
}

GATEWAY_URL = "http://127.0.0.1:8000"

@app.route("/")
def admin_dashboard():
    return render_template("admin.html")

@app.route("/api/admin/status", methods=["GET"])
def get_system_status():
    status = {}
    for name, cfg in SERVICES.items():
        try:
            res = requests.get(f"{cfg['url']}/health", timeout=1)
            status[name] = {"online": res.status_code == 200, "data": res.json() if res.status_code == 200 else None}
        except Exception:
            status[name] = {"online": False, "data": None}

    # Gateway Circuit States
    try:
        gw_res = requests.get(f"{GATEWAY_URL}/api/v1/gateway/status", timeout=1)
        gateway_data = gw_res.json() if gw_res.status_code == 200 else {}
    except Exception:
        gateway_data = {"gateway_status": "OFFLINE", "circuit_states": {}}

    return jsonify({"services": status, "gateway": gateway_data}), 200

@app.route("/api/admin/trigger-chaos", methods=["POST"])
def trigger_chaos():
    data = request.json or {}
    service_name = data.get("service", "user-service")
    
    if service_name in SERVICES and SERVICES[service_name]["chaos_leak"]:
        try:
            res = requests.post(SERVICES[service_name]["chaos_leak"], timeout=2)
            return jsonify({"status": "SUCCESS", "response": res.json()}), 200
        except Exception as e:
            return jsonify({"status": "ERROR", "message": str(e)}), 500

    return jsonify({"status": "ERROR", "message": f"No chaos route available for {service_name}"}), 400

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=9000)