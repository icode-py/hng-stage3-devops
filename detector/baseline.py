import time, logging, threading, math
from collections import deque
logger = logging.getLogger('baseline')

class BaselineManager:
    def __init__(self, config, notifier):
        self.window_minutes = config['baseline_window_minutes']
        self.recalc_interval = config['baseline_recalc_interval']
        self.min_samples = config['baseline_min_samples']
        self.notifier = notifier
        self.audit_log = config['audit_log_file']
        self.counts = deque(maxlen=self.window_minutes * 60)
        self.effective_mean = 1
        self.effective_stddev = 0.5
        self.error_mean = 0
        self.sample_count = 0
        self.running = True
        threading.Thread(target=self._recalc_loop, daemon=True).start()
    def add_second_count(self, count):
        self.counts.append(count)
        self.sample_count += 1
    def get_baseline(self):
        return {'mean': self.effective_mean, 'stddev': self.effective_stddev, 'error_mean': self.error_mean, 'samples': self.sample_count}
    def _recalc_loop(self):
        while self.running:
            time.sleep(self.recalc_interval)
            self._calculate_baseline()
    def _calculate_baseline(self):
        if len(self.counts) < self.min_samples:
            self.effective_mean = max(1, len(self.counts) / 60)
            self.effective_stddev = self.effective_mean * 0.5
            return
        counts_list = list(self.counts)
        self.effective_mean = sum(counts_list) / len(counts_list)
        variance = sum((x - self.effective_mean) ** 2 for x in counts_list) / len(counts_list)
        self.effective_stddev = math.sqrt(variance)
        if self.effective_mean < 1: self.effective_mean = 1
        if self.effective_stddev < 0.5: self.effective_stddev = 0.5
        self._log_audit('BASELINE_RECALC', f'mean={self.effective_mean:.2f} stddev={self.effective_stddev:.2f} samples={len(counts_list)}')
        logger.info(f"Baseline recalculated - mean: {self.effective_mean:.2f}, stddev: {self.effective_stddev:.2f}")
    def _log_audit(self, action, details):
        timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
        try:
            with open(self.audit_log, 'a') as f:
                f.write(f"[{timestamp}] {action} | {details}\n")
        except Exception:
            pass
