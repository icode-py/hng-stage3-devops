import json, logging, requests, time
logger = logging.getLogger('notifier')

class SlackNotifier:
    def __init__(self, config):
        self.webhook_url = config.get('slack_webhook_url', '')
        self.enabled = bool(self.webhook_url)
        if not self.enabled:
            logger.warning("Slack webhook URL not configured")
    def send_ban_alert(self, ip, rate, baseline, duration):
        if not self.enabled: return
        self._send({"text": f"🚫 *IP BLOCKED*\n• IP: `{ip}`\n• Condition: Rate anomaly\n• Current Rate: {rate:.2f} req/s\n• Baseline Mean: {baseline['mean']:.2f}\n• Ban Duration: {duration}s\n• Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}"})
    def send_unban_alert(self, ip, tier):
        if not self.enabled: return
        self._send({"text": f"✅ *IP UNBANNED*\n• IP: `{ip}`\n• Ban Tier: {tier}\n• Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}"})
    def send_global_alert(self, rate, baseline):
        if not self.enabled: return
        self._send({"text": f"🌐 *GLOBAL ANOMALY DETECTED*\n• Current Rate: {rate:.2f} req/s\n• Baseline Mean: {baseline['mean']:.2f}\n• Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}"})
    def _send(self, message):
        try:
            requests.post(self.webhook_url, data=json.dumps(message), headers={'Content-Type': 'application/json'}, timeout=5)
        except Exception as e:
            logger.error(f"Slack failed: {e}")
