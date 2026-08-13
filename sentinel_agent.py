import time
import requests
import subprocess
import sys
import os
from anomaly_detector.detector import ResourceAnomalyDetector

SERVICES = {
    "user-service": {"url": "http://127.0.0.1:5001/health", "script": os.path.join("user-service", "app.py"), "process": None},
    "product-service": {"url": "http://127.0.0.1:5002/health", "script": os.path.join("product-service", "app.py"), "process": None},
    "order-service": {"url": "http://127.0.0.1:5003/health", "script": os.path.join("order-service", "app.py"), "process": None}
}

DASHBOARD_SCRIPT = os.path.join("dashboard", "app.py")
DASHBOARD_URL = "http://127.0.0.1:5000"
CHECK_INTERVAL = 2

ADMIN_PANEL_SCRIPT = os.path.join("admin_panel", "app.py")

# Inside monitor_loop():
print("[SentinelOps] Booting Developer Admin Panel on Port 9000...")
subprocess.Popen([sys.executable, ADMIN_PANEL_SCRIPT])

detector = ResourceAnomalyDetector()

def push_log(message):
    try:
        requests.post(f"{DASHBOARD_URL}/api/logs", json={"message": message}, timeout=1)
    except Exception:
        pass

def start_service(name):
    cfg = SERVICES[name]
    cfg["process"] = subprocess.Popen([sys.executable, cfg["script"]])
    time.sleep(1)

def heal_service(name, reason, action_type="RECOVERY"):
    alert_msg = f"[{action_type}] '{name}' flag: {reason}. Executing preemptive restart..."
    print(f"\n{alert_msg}")
    push_log(alert_msg)
    
    proc = SERVICES[name]["process"]
    if proc and proc.poll() is None:
        proc.terminate()
        proc.wait()

    start_service(name)
    success_msg = f"SUCCESS: '{name}' auto-healed preemptively!"
    print(f"{success_msg}\n")
    push_log(success_msg)
    
GATEWAY_SCRIPT = os.path.join("api_gateway", "gateway.py")

# Inside monitor_loop():
print("[SentinelOps] Booting Gateway on Port 8000...")
subprocess.Popen([sys.executable, GATEWAY_SCRIPT])

def monitor_loop():
    print("[SentinelOps] Booting Dashboard UI...")
    subprocess.Popen([sys.executable, DASHBOARD_SCRIPT])
    time.sleep(2)

    for name, cfg in SERVICES.items():
        try:
            requests.get(cfg["url"], timeout=1)
        except requests.exceptions.RequestException:
            start_service(name)

    while True:
        telemetry = {}
        for name, cfg in SERVICES.items():
            try:
                res = requests.get(cfg["url"], timeout=2)
                if res.status_code == 200:
                    data = res.json()
                    metrics = data["metrics"]
                    cpu = metrics["cpu_percent"]
                    ram = metrics["memory_percent"]

                    # 1. Run Anomaly Detection
                    analysis = detector.analyze(name, cpu, ram)
                    
                    if analysis["anomaly"]:
                        telemetry[name] = {"status": "PREDICTED_FAILURE", "cpu": cpu, "ram": ram}
                        heal_service(name, analysis["reason"], action_type=analysis["type"])
                    else:
                        telemetry[name] = {"status": data["status"].upper(), "cpu": cpu, "ram": ram}
                else:
                    telemetry[name] = {"status": "DOWN", "cpu": 0, "ram": 0}
                    heal_service(name, f"HTTP {res.status_code}")
            except Exception:
                telemetry[name] = {"status": "DOWN", "cpu": 0, "ram": 0}
                heal_service(name, "Service Crash / Unreachable")

        try:
            requests.post(f"{DASHBOARD_URL}/api/telemetry", json=telemetry, timeout=1)
        except Exception:
            pass

        time.sleep(CHECK_INTERVAL)

if __name__ == "__main__":
    monitor_loop()