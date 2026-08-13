import sys
import subprocess
from typing import Dict, Any, List

class FirewallManager:
    def __init__(self, dry_run: bool = False):
        self.dry_run = dry_run
        self.is_windows = sys.platform.startswith("win32")

    def _execute_command(self, cmd: List[str]) -> Dict[str, Any]:
        """Executes system commands safely with error handling."""
        if self.dry_run:
            return {"status": "DRY_RUN", "command": " ".join(cmd), "success": True}

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True
            )
            return {
                "status": "SUCCESS",
                "output": result.stdout.strip(),
                "success": True
            }
        except subprocess.CalledProcessError as e:
            return {
                "status": "ERROR",
                "error": e.stderr.strip() or e.stdout.strip(),
                "success": False
            }
        except Exception as ex:
            return {
                "status": "EXCEPTIONAL_FAILURE",
                "error": str(ex),
                "success": False
            }

    def block_ip(self, ip_address: str, reason: str = "Automated threat response") -> Dict[str, Any]:
        """Blocks an IP address using UFW (Linux) or Windows Firewall (Windows)."""
        rule_name = f"SentinelOps_Block_{ip_address.replace('.', '_')}"

        if self.is_windows:
            cmd = [
                "powershell", "-Command",
                f"New-NetFirewallRule -DisplayName '{rule_name}' -Direction Inbound "
                f"-Action Block -RemoteAddress '{ip_address}' -Description '{reason}'"
            ]
        else:
            cmd = ["ufw", "deny", "from", ip_address, "to", "any", "comment", f"SentinelOps: {reason}"]

        res = self._execute_command(cmd)
        res["ip"] = ip_address
        res["rule_name"] = rule_name
        return res

    def unblock_ip(self, ip_address: str) -> Dict[str, Any]:
        """Removes a previously applied block rule."""
        rule_name = f"SentinelOps_Block_{ip_address.replace('.', '_')}"

        if self.is_windows:
            cmd = ["powershell", "-Command", f"Remove-NetFirewallRule -DisplayName '{rule_name}'"]
        else:
            cmd = ["ufw", "delete", "deny", "from", ip_address]

        res = self._execute_command(cmd)
        res["ip"] = ip_address
        return res

    def auto_mitigate_alerts(self, alerts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Parses log analyzer alerts, extracts offending IPs, and blocks them."""
        results = []
        blocked_ips = set()

        for alert in alerts:
            ip = alert.get("ip")
            threat_type = alert.get("type", "Security Threat")
            
            if ip and ip not in blocked_ips:
                blocked_ips.add(ip)
                res = self.block_ip(ip, reason=threat_type)
                results.append(res)

        return results