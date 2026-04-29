import time, json, logging
from collections import defaultdict
logger = logging.getLogger('monitor')

class LogMonitor:
    def __init__(self, config, detector, baseline_manager):
        self.log_file = config['log_file']
        self.detector = detector
        self.baseline_manager = baseline_manager
        self.running = False
        self.per_second_counts = defaultdict(int)
        self.current_second = int(time.time())
        self.ip_counts = defaultdict(int)
        self.global_count = 0
    def start(self):
        self.running = True
        logger.info(f"Starting log monitor on {self.log_file}")
        with open(self.log_file, 'r') as f:
            f.seek(0, 2)
            while self.running:
                line = f.readline()
                if line:
                    self.process_line(line.strip())
                else:
                    time.sleep(0.1)
    def stop(self):
        self.running = False
    def process_line(self, line):
        try:
            entry = json.loads(line)
            self._process_entry(entry)
        except json.JSONDecodeError:
            pass
    def _process_entry(self, entry):
        source_ip = entry.get('source_ip', 'unknown')
        timestamp = entry.get('timestamp', '')
        status = entry.get('status', 200)
        self.ip_counts[source_ip] += 1
        self.global_count += 1
        current = int(time.time())
        if current != self.current_second:
            self.baseline_manager.add_second_count(self.per_second_counts[self.current_second])
            self.per_second_counts.clear()
            self.current_second = current
        self.per_second_counts[current] += 1
        if hasattr(self.detector, 'dashboard') and self.detector.dashboard:
            top_ips = sorted(self.ip_counts.items(), key=lambda x: x[1], reverse=True)
            self.detector.dashboard.update_metrics(self.global_count, top_ips)
        self.detector.process_request(source_ip, timestamp, status)
