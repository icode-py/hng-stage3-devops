# HNG Stage 3 - Anomaly Detection Engine

Real-time DDoS detection tool that monitors HTTP traffic, learns normal patterns, and automatically blocks malicious IPs.

## Live URLs
- **Dashboard**: http://32.196.248.7:5050
- **Server IP**: 32.196.248.7

## Language Choice
Python was chosen for rapid development, readable syntax, and strong ecosystem for system-level operations (iptables, process monitoring).

## How It Works

### Sliding Window
Two deque-based windows track per-IP and global request rates over 60 seconds. Old entries are evicted on each new request.

### Rolling Baseline
Computes mean and standard deviation from a 30-minute window of per-second request counts, recalculated every 60 seconds.

### Detection Logic
An IP is flagged as anomalous if:
- Z-score > 3.0, OR
- Rate > 5x baseline mean

### Blocking
Anomalous IPs get iptables DROP rules. Bans escalate: 10min → 30min → 2hr → permanent.

### Auto-Unban
IPs are released on a backoff schedule with Slack notifications on every ban and unban.

## Setup from Fresh VPS

```bash
# 1. Update and install Docker
sudo apt update && sudo apt upgrade -y
curl -fsSL https://get.docker.com | sudo sh
sudo apt install -y docker-compose-plugin

# 2. Whitelist your IP
sudo iptables -I INPUT -s YOUR_IP -j ACCEPT

# 3. Clone and start
git clone https://github.com/YOUR_USERNAME/hng-stage3.git
cd hng-stage3
docker compose up -d --build
Repository Structure
text
detector/          # Detection engine (Python)
  main.py          # Orchestrator
  monitor.py       # Log tailer
  baseline.py      # Rolling baseline
  detector.py      # Anomaly detection
  blocker.py       # iptables management
  unbanner.py      # Auto-unban scheduler
  notifier.py      # Slack alerts
  dashboard.py     # Web UI
nginx/             # Nginx config
  nginx.conf       # Reverse proxy + JSON logging
Blog Post
[Link to your blog post]
