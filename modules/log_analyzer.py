import os
import re
import sys
from pathlib import Path
from collections import Counter
from typing import Dict, List, Any, Optional

class LogAnalyzer:
    NGINX_PATTERN = re.compile(
        r'^(?P<client_ip>\S+) \S+ \S+ \[(?P<timestamp>[^\]]+)\] "'
        r'(?P<method>\S+) (?P<request_path>\S+) \S+" (?P<status>\d{3}) '
        r'(?P<bytes_sent>\d+|-) "(?P<referrer>[^"]*)" "(?P<user_agent>[^"]*)"'
    )

    SECURITY_PATTERNS = {
        "SQL Injection": re.compile(r'(?i)(union\s+select|select\s+.*\s+from|drop\s+table|\bOR\b\s+1=1|--|\bAND\b\s+1=1)'),
        "Path Traversal": re.compile(r'(\.\.\/|\.\.\\|%2e%2e%2f|%2e%2e\/)'),
        "XSS (Cross-Site Scripting)": re.compile(r'(?i)(<script>|javascript:|onerror=|onload=)'),
        "Sensitive File Probing": re.compile(r'(\.env|\.git/config|etc/passwd|wp-config\.php|phpinfo\.php)')
    }

    SSH_FAILED_PATTERN = re.compile(r'Failed password for (invalid user )?(?P<user>\S+) from (?P<ip>\S+) port')

    @staticmethod
    def get_default_paths() -> Dict[str, Path]:
        """Auto-detects OS platform and returns appropriate default log paths."""
        project_root = Path(__file__).resolve().parent.parent

        if sys.platform.startswith("win32"):
            nginx_path = Path("C:/nginx/logs/access.log")
            if not nginx_path.exists():
                nginx_path = project_root / "logs" / "sample_access.log"
            auth_path = project_root / "logs" / "sample_auth.log"

        elif sys.platform.startswith("darwin"):
            nginx_path = Path("/usr/local/var/log/nginx/access.log")
            auth_path = Path("/var/log/system.log")

        else:
            nginx_path = Path("/var/log/nginx/access.log")
            auth_path = Path("/var/log/auth.log")

        return {
            "nginx": nginx_path,
            "auth": auth_path
        }

    def parse_nginx_access_log(self, file_path: Optional[str] = None) -> Dict[str, Any]:
        """Parses Nginx access logs. Uses OS-detected default if file_path is omitted."""
        default_nginx = self.get_default_paths()["nginx"]
        target_path = Path(file_path) if file_path else default_nginx

        if not target_path.exists():
            return {
                "error": f"File not found: {target_path}",
                "platform": sys.platform,
                "tip": f"Provide a custom path via --file or place a sample log at {default_nginx}"
            }

        total_requests = 0
        status_codes = Counter()
        top_ips = Counter()
        suspicious_events = []

        with open(target_path, 'r', encoding='utf-8', errors='ignore') as f:
            for line_num, line in enumerate(f, start=1):
                match = self.NGINX_PATTERN.match(line.strip())
                if not match:
                    continue

                data = match.groupdict()
                total_requests += 1
                status_codes[data['status']] += 1
                top_ips[data['client_ip']] += 1

                req_path = data['request_path']
                for threat_type, pattern in self.SECURITY_PATTERNS.items():
                    if pattern.search(req_path):
                        suspicious_events.append({
                            "line": line_num,
                            "type": threat_type,
                            "ip": data['client_ip'],
                            "path": req_path,
                            "timestamp": data['timestamp']
                        })

        return {
            "parsed_file": str(target_path),
            "total_requests": total_requests,
            "status_summary": dict(status_codes),
            "top_clients": top_ips.most_common(5),
            "security_alerts": suspicious_events[:10]
        }

    def parse_auth_log(self, file_path: Optional[str] = None) -> Dict[str, Any]:
        """Parses Auth logs for brute-force attacks. Uses OS-detected default if file_path is omitted."""
        default_auth = self.get_default_paths()["auth"]
        target_path = Path(file_path) if file_path else default_auth

        if not target_path.exists():
            return {
                "error": f"File not found: {target_path}",
                "platform": sys.platform,
                "tip": "Specify an accessible path using --file"
            }

        failed_attempts = Counter()

        with open(target_path, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                match = self.SSH_FAILED_PATTERN.search(line)
                if match:
                    failed_attempts[match.group("ip")] += 1

        brute_force_suspects = {ip: count for ip, count in failed_attempts.items() if count >= 5}

        return {
            "parsed_file": str(target_path),
            "total_failed_logins": sum(failed_attempts.values()),
            "brute_force_suspects": brute_force_suspects,
            "top_offending_ips": failed_attempts.most_common(5)
        }


# Standalone function (NO INDENTATION) for sentinel.py to import
def analyze_logs(file_path=None, log_type="nginx", auto_block=False, dry_run=False, json_output=False):
    analyzer = LogAnalyzer()
    
    if log_type == "auth":
        results = analyzer.parse_auth_log(file_path)
    else:
        results = analyzer.parse_nginx_access_log(file_path)

    # Optional: Log action if auto-block is active
    if auto_block:
        results["auto_block_status"] = "Simulated (Dry-Run)" if dry_run else "Active"

    return results