import subprocess, time, logging, ipaddress
logger = logging.getLogger('blocker')

class IPBlocker:
    def __init__(self, config, notifier):
        self.config = config
        self.notifier = notifier
        self.safe_ips = config.get('safe_ips', [])
        self.audit_log = config['audit_log_file']
        self.blocked_ips = {}
    def block(self, ip, rate, baseline, zscore=None, rate_ratio=None):
        if not ip or ip.strip() == '': return False
        if self._is_safe(ip):
            logger.info(f"Skipping block for SAFE IP: {ip}")
            return False
        if ip in self.blocked_ips: return False
        try:
            subprocess.run(['iptables', '-A', 'INPUT', '-s', ip, '-j', 'DROP'], check=True, timeout=5)
            self.blocked_ips[ip] = {'time': time.time(), 'tier': 0}
            condition = f"zscore={zscore:.2f}" if zscore else f"rate_ratio={rate_ratio:.2f}"
            self._log_audit('BAN', f'{ip} | {condition} | rate={rate} | baseline={baseline["mean"]:.2f} | duration=600s')
            self.notifier.send_ban_alert(ip, rate, baseline, 600)
            logger.info(f"Blocked IP: {ip}")
            return True
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to block IP {ip}: {e}")
            return False
    def unblock(self, ip):
        if ip not in self.blocked_ips: return False
        try:
            subprocess.run(['iptables', '-D', 'INPUT', '-s', ip, '-j', 'DROP'], check=True, timeout=5)
            tier = self.blocked_ips[ip]['tier']
            del self.blocked_ips[ip]
            self._log_audit('UNBAN', f'{ip} | tier={tier}')
            self.notifier.send_unban_alert(ip, tier)
            return True
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to unblock IP {ip}: {e}")
            return False
    def _is_safe(self, ip):
        if not ip: return True
        for safe in self.safe_ips:
            try:
                if '/' in safe:
                    if ipaddress.ip_address(ip) in ipaddress.ip_network(safe, strict=False): return True
                else:
                    if ip == safe: return True
            except ValueError: continue
        return False
    def _log_audit(self, action, details):
        timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
        try:
            with open(self.audit_log, 'a') as f:
                f.write(f"[{timestamp}] {action} | {details}\n")
        except Exception: pass
    def get_banned_ips(self):
        return list(self.blocked_ips.keys())
