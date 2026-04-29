import time, logging
from collections import deque
logger = logging.getLogger('detector')

class AnomalyDetector:
    def __init__(self, config, baseline_manager, blocker, notifier):
        self.baseline_manager = baseline_manager
        self.blocker = blocker
        self.notifier = notifier
        self.config = config
        self.zscore_threshold = config['zscore_threshold']
        self.rate_multiplier = config['rate_multiplier_threshold']
        self.error_multiplier = config['error_rate_multiplier']
        self.ip_requests = {}
        self.ip_errors = {}
        self.global_requests = deque()
        self.window_size = config['window_size']
        self.dashboard = None
    def process_request(self, source_ip, timestamp, status):
        now = time.time()
        if source_ip not in self.ip_requests:
            self.ip_requests[source_ip] = deque()
            self.ip_errors[source_ip] = 0
        self.ip_requests[source_ip].append(now)
        self.global_requests.append(now)
        if status >= 400:
            self.ip_errors[source_ip] += 1
        self._clean_windows(now)
        self._check_ip_anomaly(source_ip)
        self._check_global_anomaly()
    def _clean_windows(self, now):
        cutoff = now - self.window_size
        while self.global_requests and self.global_requests[0] < cutoff:
            self.global_requests.popleft()
        for ip in list(self.ip_requests.keys()):
            while self.ip_requests[ip] and self.ip_requests[ip][0] < cutoff:
                self.ip_requests[ip].popleft()
    def _check_ip_anomaly(self, ip):
        rate = len(self.ip_requests[ip])
        baseline = self.baseline_manager.get_baseline()
        if baseline['mean'] <= 0: return
        zscore = (rate - baseline['mean']) / max(baseline['stddev'], 0.01)
        rate_ratio = rate / max(baseline['mean'], 0.01)
        if zscore > self.zscore_threshold or rate_ratio > self.rate_multiplier:
            self.blocker.block(ip, rate, baseline, zscore, rate_ratio)
    def _check_global_anomaly(self):
        global_rate = len(self.global_requests)
        baseline = self.baseline_manager.get_baseline()
        if baseline['mean'] <= 0: return
        zscore = (global_rate - baseline['mean']) / max(baseline['stddev'], 0.01)
        rate_ratio = global_rate / max(baseline['mean'], 0.01)
        if zscore > self.zscore_threshold or rate_ratio > self.rate_multiplier:
            self.notifier.send_global_alert(global_rate, baseline)
