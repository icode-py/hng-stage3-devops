#!/usr/bin/env python3
import os, sys, time, signal, threading, logging, yaml
from monitor import LogMonitor
from baseline import BaselineManager
from detector import AnomalyDetector
from blocker import IPBlocker
from unbanner import AutoUnbanner
from notifier import SlackNotifier
from dashboard import MetricsDashboard

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('main')

class DetectionEngine:
    def __init__(self, config_path):
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        os.makedirs(os.path.dirname(self.config['audit_log_file']), exist_ok=True)
        self.notifier = SlackNotifier(self.config)
        self.blocker = IPBlocker(self.config, self.notifier)
        self.unbanner = AutoUnbanner(self.config, self.blocker, self.notifier)
        self.baseline_manager = BaselineManager(self.config, self.notifier)
        self.dashboard = MetricsDashboard(self.config, self.blocker, self.baseline_manager)
        self.detector = AnomalyDetector(self.config, self.baseline_manager, self.blocker, self.notifier)
        self.detector.dashboard = self.dashboard
        self.monitor = LogMonitor(self.config, self.detector, self.baseline_manager)
        self.running = True
        signal.signal(signal.SIGTERM, self.shutdown)
        signal.signal(signal.SIGINT, self.shutdown)
    def shutdown(self, signum, frame):
        logger.info("Shutting down...")
        self.running = False
        self.monitor.stop()
        sys.exit(0)
    def start(self):
        logger.info("Starting HNG Anomaly Detection Engine")
        threading.Thread(target=self.monitor.start, daemon=True).start()
        threading.Thread(target=self.unbanner.start, daemon=True).start()
        self.dashboard.start()

if __name__ == '__main__':
    engine = DetectionEngine(os.environ.get('CONFIG_PATH', 'config.yaml'))
    engine.start()
