import time, logging
logger = logging.getLogger('unbanner')

class AutoUnbanner:
    def __init__(self, config, blocker, notifier):
        self.blocker = blocker
        self.notifier = notifier
        self.ban_tiers = config.get('ban_tiers', [600, 1800, 7200, 0])
        self.running = False
    def start(self):
        self.running = True
        while self.running:
            now = time.time()
            for ip in list(self.blocker.blocked_ips.keys()):
                info = self.blocker.blocked_ips[ip]
                duration = self.ban_tiers[min(info['tier'], len(self.ban_tiers)-1)]
                if duration > 0 and now - info['time'] >= duration:
                    if info['tier'] + 1 < len(self.ban_tiers):
                        self.blocker.blocked_ips[ip]['tier'] += 1
                        self.blocker.blocked_ips[ip]['time'] = now
            time.sleep(60)
