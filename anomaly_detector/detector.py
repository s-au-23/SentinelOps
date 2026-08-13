from collections import deque

class ResourceAnomalyDetector:
    def __init__(self, window_size=5, memory_leak_threshold=2.0, cpu_spike_threshold=85.0):
        self.window_size = window_size
        self.memory_leak_threshold = memory_leak_threshold
        self.cpu_spike_threshold = cpu_spike_threshold
        # Stores last N readings per service
        self.history = {}

    def analyze(self, service_name, cpu, ram):
        if service_name not in self.history:
            self.history[service_name] = {
                "cpu": deque(maxlen=self.window_size),
                "ram": deque(maxlen=self.window_size)
            }

        hist = self.history[service_name]
        hist["cpu"].append(cpu)
        hist["ram"].append(ram)

        # Need at least 3 points to detect trends
        if len(hist["ram"]) < 3:
            return {"anomaly": False, "reason": None}

        # 1. Detect Memory Leak (Strict upward trend in RAM over window)
        ram_list = list(hist["ram"])
        ram_diffs = [ram_list[i] - ram_list[i-1] for i in range(1, len(ram_list))]
        is_consistently_increasing = all(diff > 0 for diff in ram_diffs)
        total_ram_growth = ram_list[-1] - ram_list[0]

        if is_consistently_increasing and total_ram_growth >= self.memory_leak_threshold:
            return {
                "anomaly": True,
                "type": "PREDICTIVE_MEMORY_LEAK",
                "reason": f"RAM growing steadily (+{round(total_ram_growth, 1)}% over window)"
            }

        # 2. Detect Sustained CPU Spike
        avg_cpu = sum(hist["cpu"]) / len(hist["cpu"])
        if avg_cpu >= self.cpu_spike_threshold:
            return {
                "anomaly": True,
                "type": "SUSTAINED_CPU_SPIKE",
                "reason": f"Average CPU high ({round(avg_cpu, 1)}% over window)"
            }

        return {"anomaly": False, "reason": None}