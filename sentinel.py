import argparse
from faulthandler import is_enabled
import json
import sys
from modules.system_monitor import SystemMonitor
from modules.log_analyzer import LogAnalyzer
from modules.firewall_manager import FirewallManager
from modules.config_loader import ConfigLoader

# Initialize it where needed:
config = ConfigLoader().config
from modules.log_analyzer import analyze_logs

from modules.config_loader import ConfigLoader
from notifier import WebhookNotifier

# 1. Load config
cfg = ConfigLoader()
platform, webhook_url, is_enabled = cfg.get_webhook_details()

# 2. Check enabled state before creating notifier
if is_enabled:
    if webhook_url:
        # Pass parameters explicitly in the right order
        notifier = WebhookNotifier(webhook_url=webhook_url, platform=platform)
        
        # Send alert
        notifier.send_block_alert(
            ip="192.168.1.100", 
            reason="Nginx log threat detected", 
            count=10
        )
    else:
        print("[SentinelOps] Warning: Notifications enabled, but Webhook URL is missing.")
else:
    print("[SentinelOps] Webhook notifications are disabled in config.json.")
def main():
    parser = argparse.ArgumentParser(
        prog="sentinel",
        description="SentinelOps - Automated Systems & Operations Toolkit"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Health command
    sys_parser = subparsers.add_parser("health", help="Check system metrics")
    sys_parser.add_argument("--json", action="store_true", help="Raw JSON output")

    # Logs command
    log_parser = subparsers.add_parser("logs", help="Scan log files for threats and errors")
    log_parser.add_argument("--type", choices=["nginx", "auth"], default="nginx", help="Type of log to analyze (default: nginx)")
    log_parser.add_argument("--file", type=str, help="Custom log file path (overrides OS default)")
    log_parser.add_argument("--json", action="store_true", help="Raw JSON output")
    log_parser.add_argument("--auto-block", action="store_true", help="Automatically block detected malicious IPs")
    log_parser.add_argument("--dry-run", action="store_true", help="Simulate actions without applying changes")
    
    # Standalone Firewall Management Command
    fw_parser = subparsers.add_parser("firewall", help="Manage firewall rules directly")
    fw_parser.add_argument("--block", type=str, help="IP address to block")
    fw_parser.add_argument("--unblock", type=str, help="IP address to unblock")
    fw_parser.add_argument("--reason", type=str, default="Manual CLI block", help="Reason for rule")
    fw_parser.add_argument("--dry-run", action="store_true", help="Simulate firewall actions without modifying rules")
    fw_parser.add_argument("--json", action="store_true", help="Raw JSON output")

    args = parser.parse_args()

    if args.command == "health":
        monitor = SystemMonitor()
        metrics = monitor.run_full_check()
        print(json.dumps(metrics, indent=2) if args.json else f"CPU: {metrics['cpu']['usage_percent']}% | RAM: {metrics['memory']['usage_percent']}%")

    elif args.command == "logs":
        analyzer = LogAnalyzer()
        
        if args.type == "nginx":
            result = analyzer.parse_nginx_access_log(args.file)
        elif args.type == "auth":
            result = analyzer.parse_auth_log(args.file)

        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if "error" in result:
                print(f"\n[ERROR] {result['error']}")
                print(f"Platform: {result['platform']} | Tip: {result['tip']}\n")
            else:
                print(f"\n=== Log Analysis ({result['parsed_file']}) ===")
                print(f"Total Entries: {result.get('total_requests') or result.get('total_failed_logins')}")
                print(f"Details: {json.dumps(result, indent=2)}\n")
    elif args.command == "firewall":
        fw = FirewallManager(dry_run=args.dry_run)
        
        if args.block:
            res = fw.block_ip(args.block, reason=args.reason)
            print(json.dumps(res, indent=2))
        elif args.unblock:
            res = fw.unblock_ip(args.unblock)
            print(json.dumps(res, indent=2))
        else:
            fw_parser.print_help()            

    else:
        parser.print_help()

def process_blocking_action(ip_address: str, reason: str, count: int):
    # Load settings from config.json
    cfg = ConfigLoader()
    platform, webhook_url, is_enabled = cfg.get_webhook_details()

    # Perform blocking logic...
    print(f"[SentinelOps] Blocked IP: {ip_address}")

    # Send notification if enabled
    if is_enabled:
        if not webhook_url:
            print(f"[SentinelOps] Warning: No Webhook URL found for platform '{platform}'.")
            return

        notifier = WebhookNotifier(webhook_url=webhook_url, platform=platform)
        notifier.send_block_alert(ip=ip_address, reason=reason, count=count)
    else:
        print("[SentinelOps] Webhook notifications are currently disabled in config.")

# Example test run
if __name__ == "__main__":
    process_blocking_action("203.0.113.42", "Brute-force attempt detected", 15)

if __name__ == "__main__":
    main()