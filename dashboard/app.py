from flask import Flask, render_template, jsonify, request

app = Flask(__name__)

# Global storage for telemetry and logs
telemetry_data = {}
logs_data = []

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/telemetry", methods=["GET", "POST"])
def handle_telemetry():
    global telemetry_data
    if request.method == "POST":
        telemetry_data = request.json
        return jsonify({"status": "ok"}), 200
    return jsonify(telemetry_data), 200

@app.route("/api/logs", methods=["GET", "POST"])
def handle_logs():
    global logs_data
    if request.method == "POST":
        logs_data.append(request.json.get("message"))
        if len(logs_data) > 50:  # Keep last 50 logs
            logs_data.pop(0)
        return jsonify({"status": "ok"}), 200
    return jsonify(logs_data), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)