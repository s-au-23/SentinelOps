import os
import psutil
from typing import Dict, Any

class SystemMonitor:
    def __init__(self, cpu_thresh: float = 85.0, ram_thresh: float = 85.0, disk_thresh: float = 90.0):
        self.cpu_thresh = cpu_thresh
        self.ram_thresh = ram_thresh
        self.disk_thresh = disk_thresh

    def get_cpu_metrics(self) -> Dict[str, Any]:
        usage = psutil.cpu_percent(interval=1)
        load_avg = os.getloadavg() if hasattr(os, "getloadavg") else (0, 0, 0)
        return {
            "usage_percent": usage,
            "load_1m": load_avg[0],
            "load_5m": load_avg[1],
            "status": "CRITICAL" if usage >= self.cpu_thresh else "OK"
        }

    def get_memory_metrics(self) -> Dict[str, Any]:
        mem = psutil.virtual_memory()
        return {
            "total_gb": round(mem.total / (1024**3), 2),
            "used_gb": round(mem.used / (1024**3), 2),
            "available_gb": round(mem.available / (1024**3), 2),
            "usage_percent": mem.percent,
            "status": "CRITICAL" if mem.percent >= self.ram_thresh else "OK"
        }

    def get_disk_metrics(self, path: str = "/") -> Dict[str, Any]:
        disk = psutil.disk_usage(path)
        return {
            "total_gb": round(disk.total / (1024**3), 2),
            "free_gb": round(disk.free / (1024**3), 2),
            "usage_percent": disk.percent,
            "status": "CRITICAL" if disk.percent >= self.disk_thresh else "OK"
        }

    def get_top_processes(self, count: int = 5) -> list:
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                processes.append(proc.info)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        
        # Sort processes by CPU usage descending
        return sorted(processes, key=lambda p: p['cpu_percent'] or 0, reverse=True)[:count]

    def run_full_check(self) -> Dict[str, Any]:
        return {
            "cpu": self.get_cpu_metrics(),
            "memory": self.get_memory_metrics(),
            "disk": self.get_disk_metrics(),
            "top_processes": self.get_top_processes()
        }