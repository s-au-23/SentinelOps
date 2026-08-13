import json
import requests

class WebhookNotifier:
    def __init__(self, webhook_url: str, platform: str = "slack"):
        """
        :param webhook_url: Incoming webhook URL from Slack or Discord
        :param platform: Target platform ('slack' or 'discord')
        """
        self.webhook_url = webhook_url
        self.platform = platform.lower()

    def _build_slack_payload(self, ip: str, reason: str, count: int) -> dict:
        return {
            "blocks": [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": "🚨 SentinelOps: IP Blocked",
                        "emoji": True
                    }
                },
                {
                    "type": "section",
                    "fields": [
                        {"type": "mrkdwn", "text": f"*IP Address:*\n`{ip}`"},
                        {"type": "mrkdwn", "text": f"*Failed Requests:*\n`{count}`"},
                        {"type": "mrkdwn", "text": f"*Reason:*\n{reason}"},
                        {"type": "mrkdwn", "text": f"*Action Taken:*\nFirewall Rule Added"}
                    ]
                }
            ]
        }

    def _build_discord_payload(self, ip: str, reason: str, count: int) -> dict:
        return {
            "username": "SentinelOps Alert",
            "embeds": [
                {
                    "title": "🚨 SentinelOps: IP Blocked",
                    "color": 15158332,  # Red hex color
                    "fields": [
                        {"name": "IP Address", "value": f"`{ip}`", "inline": True},
                        {"name": "Failed Requests", "value": f"`{count}`", "inline": True},
                        {"name": "Reason", "value": reason, "inline": False},
                        {"name": "Action", "value": "Firewall Rule Added", "inline": False}
                    ]
                }
            ]
        }

    def send_block_alert(self, ip: str, reason: str = "Suspicious traffic threshold exceeded", count: int = 0) -> bool:
        """Sends a structured alert payload to the target webhook."""
        if not self.webhook_url:
            print("[Notifier] Error: No webhook URL provided.")
            return False

        if self.platform == "slack":
            payload = self._build_slack_payload(ip, reason, count)
        elif self.platform == "discord":
            payload = self._build_discord_payload(ip, reason, count)
        else:
            print(f"[Notifier] Unsupported platform: {self.platform}")
            return False

        try:
            response = requests.post(
                self.webhook_url,
                data=json.dumps(payload),
                headers={"Content-Type": "application/json"},
                timeout=5
            )
            response.raise_for_status()
            print(f"[Notifier] Alert successfully sent to {self.platform.capitalize()}.")
            return True
        except requests.exceptions.RequestException as e:
            print(f"[Notifier] Failed to send alert: {e}")
            return False