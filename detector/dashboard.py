import time, psutil, logging
from flask import Flask, render_template_string
from flask_cors import CORS
logger = logging.getLogger('dashboard')

DASHBOARD_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>HNG Anomaly Detection - Live Metrics</title>
    <meta http-equiv="refresh" content="3">
    <style>
        body { font-family: monospace; background: #0a0a0a; color: #00ff00; padding: 20px; }
        .header { border-bottom: 2px solid #00ff00; padding-bottom: 10px; margin-bottom: 20px; }
        .metric { margin: 10px 0; padding: 10px; border: 1px solid #00ff00; }
        .banned { color: #ff0000; }
        table { width: 100%; border-collapse: collapse; margin: 10px 0; }
        th, td { border: 1px solid #00ff00; padding: 8px; text-align: left; }
        th { background: #002200; }
    </style>
</head>
<body>
    <div class="header">
        <h1>🛡️ HNG Anomaly Detection Engine</h1>
        <p>Uptime: {{ uptime }}</p>
    </div>
    <div class="metric">
        <h3>📊 Traffic Metrics</h3>
        <p>Global Request Rate: <strong>{{ global_rate }}</strong> req/s</p>
        <p>Baseline Mean: <strong>{{ baseline_mean }}</strong></p>
        <p>Baseline StdDev: <strong>{{ baseline_stddev }}</strong></p>
    </div>
    <div class="metric">
        <h3>🚫 Banned IPs ({{ banned_count }})</h3>
        <ul>{% for ip in banned_ips %}<li class="banned">{{ ip }}</li>{% endfor %}</ul>
    </div>
    <div class="metric">
        <h3>🔥 Top 10 Source IPs</h3>
        <table>
            <tr><th>IP</th><th>Requests</th></tr>
            {% for ip, count in top_ips %}
            <tr><td>{{ ip }}</td><td>{{ count }}</td></tr>
            {% endfor %}
        </table>
    </div>
    <div class="metric">
        <h3>💻 System Resources</h3>
        <p>CPU Usage: <strong>{{ cpu_percent }}%</strong></p>
        <p>Memory Usage: <strong>{{ memory_percent }}%</strong></p>
        <p>Total Memory: <strong>{{ total_memory }}</strong></p>
    </div>
    <div class="metric">
        <h3>⏱️ Effective Baseline</h3>
        <p>Mean: <strong>{{ effective_mean }}</strong></p>
        <p>StdDev: <strong>{{ effective_stddev }}</strong></p>
    </div>
</body>
</html>
"""

class MetricsDashboard:
    def __init__(self, config, blocker, baseline_manager):
        self.config = config
        self.blocker = blocker
        self.baseline_manager = baseline_manager
        self.app = Flask(__name__)
        CORS(self.app)
        self.start_time = time.time()
        self.global_rate = 0
        self.top_ips = []
        @self.app.route('/')
        def index():
            return self._render_dashboard()
        @self.app.route('/metrics')
        def metrics():
            baseline = self.baseline_manager.get_baseline()
            return {'global_rate': self.global_rate, 'baseline_mean': baseline['mean'], 'banned_ips': self.blocker.get_banned_ips(), 'uptime': int(time.time() - self.start_time)}
    def update_metrics(self, global_rate, top_ips):
        self.global_rate = global_rate
        self.top_ips = top_ips
    def _render_dashboard(self):
        baseline = self.baseline_manager.get_baseline()
        cpu = psutil.cpu_percent()
        memory = psutil.virtual_memory()
        uptime_seconds = int(time.time() - self.start_time)
        uptime_str = f"{uptime_seconds // 3600}h {(uptime_seconds % 3600) // 60}m {uptime_seconds % 60}s"
        return render_template_string(DASHBOARD_HTML,
            uptime=uptime_str,
            global_rate=f"{self.global_rate:.2f}",
            baseline_mean=f"{baseline['mean']:.2f}",
            baseline_stddev=f"{baseline['stddev']:.2f}",
            banned_count=len(self.blocker.get_banned_ips()),
            banned_ips=self.blocker.get_banned_ips(),
            top_ips=self.top_ips[:10],
            cpu_percent=cpu,
            memory_percent=memory.percent,
            total_memory=f"{memory.total / (1024**3):.1f} GB",
            effective_mean=f"{baseline['mean']:.2f}",
            effective_stddev=f"{baseline['stddev']:.2f}")
    def start(self):
        host = self.config.get('dashboard_host', '0.0.0.0')
        port = self.config.get('dashboard_port', 5050)
        logger.info(f"Starting dashboard on {host}:{port}")
        self.app.run(host=host, port=port, debug=False)
    def stop(self):
        pass
