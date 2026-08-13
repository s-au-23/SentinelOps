import json
import os


class ConfigLoader:
    def __init__(self, config_path: str = "config.json"):
        self.config_path = config_path
        self.config = self.load_config()

    def load_config(self) -> dict:
        if not os.path.exists(self.config_path):
            print(f"[Config] File not found: {self.config_path}")
            return {}
        
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            print(f"[Config] Error parsing JSON file: {e}")
            return {}

    def get_webhook_details(self) -> tuple[str, str, bool]:
        """Extracts active platform, target webhook URL, and enabled state."""
        notif = self.config.get("notifications", {})
        enabled = notif.get("enabled", False)
        platform = notif.get("platform", "slack").lower()
        
        webhooks = notif.get("webhooks", {})
        webhook_url = webhooks.get(platform, "")

        return platform, webhook_url, enabled


# Add this helper function at the bottom so 'from modules.config_loader import load_config' works
def load_config(config_path: str = "config.json") -> dict:
    return ConfigLoader(config_path).config