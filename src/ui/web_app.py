"""Simple local web UI to start/stop the job agent and view live stats."""
import threading
import time
from collections import deque
from pathlib import Path
from typing import Deque, Dict, Optional

from flask import Flask, jsonify, request, Response

from src.config import UserProfile, settings
from src.orchestrator import JobApplicationOrchestrator
from src.utils import setup_logger

logger = setup_logger(__name__)

app = Flask(__name__)

# Shared state
_orchestrator: Optional[JobApplicationOrchestrator] = None
_worker_thread: Optional[threading.Thread] = None
_messages: Deque[str] = deque(maxlen=200)
_lock = threading.Lock()
_running = False


def _status_callback(message: str):
    with _lock:
        _messages.appendleft(f"{time.strftime('%H:%M:%S')}  {message}")


def _run_orchestrator():
    global _running
    logger.info("Orchestrator thread started")
    try:
        _status_callback("Initializing orchestrator...")
        _orchestrator.run()
        logger.info("Orchestrator.run() completed")
    except Exception as exc:
        logger.error("Agent crashed", exc_info=True)
        _status_callback(f"Error: {exc}")
    finally:
        _running = False
        _status_callback("Agent stopped.")


@app.route("/")
def index():
    return Response(
        _HTML,
        mimetype="text/html",
    )


@app.route("/start", methods=["POST"])
def start_agent():
    global _orchestrator, _worker_thread, _running
    logger.info("Received /start request")
    try:
        with _lock:
            if _running:
                logger.info("Start request ignored: agent already running")
                return jsonify({"error": "Agent already running"}), 400

            profile_path = Path("data/user_profile.json")
            if not profile_path.exists():
                logger.error("Start failed: user_profile.json missing")
                return jsonify({"error": "data/user_profile.json not found"}), 400

            user_profile = UserProfile.load_from_file(str(profile_path))
            if not Path(user_profile.resume_path).exists():
                logger.error("Start failed: resume missing at %s", user_profile.resume_path)
                return jsonify({"error": f"Resume not found at {user_profile.resume_path}"}), 400

            logger.info("Creating orchestrator...")
            _orchestrator = JobApplicationOrchestrator(
                user_profile=user_profile,
                headless=settings.headless,
                status_callback=_status_callback,
            )
            _running = True
            _messages.clear()

            _worker_thread = threading.Thread(target=_run_orchestrator, daemon=True)
            _worker_thread.start()
            logger.info("Agent thread started")

        _status_callback("Starting agent...")
        return jsonify({"ok": True})

    except Exception as exc:  # guard startup errors
        logger.error("Failed to start agent", exc_info=True)
        with _lock:
            _running = False
        return jsonify({"error": str(exc)}), 500


@app.route("/stop", methods=["POST"])
def stop_agent():
    global _orchestrator
    logger.info("Received /stop request")
    with _lock:
        if not _running or not _orchestrator:
            logger.info("Stop request ignored: agent not running")
            return jsonify({"error": "Agent not running"}), 400
        _orchestrator.request_stop()
        _status_callback("Stop requested...")
        logger.info("Stop signal issued to orchestrator")
        return jsonify({"ok": True})


@app.route("/status")
def status():
    logger.debug("Received /status request")
    with _lock:
        stats: Dict[str, int] = _orchestrator.stats.copy() if _orchestrator else {}
        messages = list(_messages)
        running = _running
    return jsonify({"running": running, "stats": stats, "messages": messages})


def main():
    port = 5000
    logger.info(f"Starting web UI on http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port, debug=False)


_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Job Application Agent</title>
  <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    /* Design Philosophy: Color Psychology + Simplicity
       - Calm blue tones reduce anxiety about job hunting
       - High contrast ensures readability (accessibility)
       - Reduced color palette prevents cognitive overload */
    :root {
      --bg: #f8fafc;
      --surface: #ffffff;
      --surface-elevated: #ffffff;
      --border: #e2e8f0;
      --border-subtle: #f1f5f9;

      --text-primary: #0f172a;
      --text-secondary: #475569;
      --text-tertiary: #94a3b8;

      --accent: #2563eb;
      --accent-hover: #1d4ed8;
      --accent-light: #dbeafe;

      --success: #10b981;
      --success-light: #d1fae5;
      --warning: #f59e0b;
      --warning-light: #fef3c7;
      --danger: #ef4444;
      --danger-light: #fee2e2;

      --shadow-sm: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
      --shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
      --shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.1);

      --radius-sm: 6px;
      --radius-md: 8px;
      --radius-lg: 12px;
      --radius-full: 9999px;

      --transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
    }

    * {
      margin: 0;
      padding: 0;
      box-sizing: border-box;
    }

    /* Design Philosophy: Simplicity & Function Over Form
       - Clean light background reduces visual noise
       - No distracting gradients or animations
       - High contrast for readability */
    body {
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
      background: var(--bg);
      color: var(--text-primary);
      min-height: 100vh;
      padding: 2rem;
      line-height: 1.6;
    }

    .container {
      max-width: 1400px;
      margin: 0 auto;
    }

    /* Design Philosophy: Visual Hierarchy & Emphasis
       - Clear heading structure guides attention
       - Calm blue accent instead of gradient rainbow
       - Reduced animation for less distraction */
    header {
      margin-bottom: 3rem;
      padding-bottom: 2rem;
      border-bottom: 1px solid var(--border);
    }

    .header-content {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 2rem;
      flex-wrap: wrap;
    }

    .brand {
      flex: 1;
      min-width: 280px;
    }

    h1 {
      font-size: 2rem;
      font-weight: 700;
      color: var(--text-primary);
      margin-bottom: 0.5rem;
      letter-spacing: -0.02em;
    }

    .subtitle {
      color: var(--text-secondary);
      font-size: 0.95rem;
      font-weight: 400;
    }

    /* Design Philosophy: User-Centric Interactions
       - Clear, instinctive button actions (Hick's Law)
       - Subtle feedback without overwhelming effects
       - Accessibility-first with proper contrast */
    .controls {
      display: flex;
      gap: 0.75rem;
      align-items: center;
      flex-wrap: wrap;
    }

    button {
      border: none;
      border-radius: var(--radius-md);
      padding: 0.75rem 1.5rem;
      font-size: 0.9rem;
      font-weight: 600;
      cursor: pointer;
      transition: var(--transition);
      font-family: 'Inter', sans-serif;
      box-shadow: var(--shadow-sm);
    }

    button:disabled {
      opacity: 0.5;
      cursor: not-allowed;
    }

    button:not(:disabled):hover {
      transform: translateY(-1px);
      box-shadow: var(--shadow-md);
    }

    button:not(:disabled):active {
      transform: translateY(0);
    }

    .btn-start {
      background: var(--accent);
      color: white;
    }

    .btn-start:not(:disabled):hover {
      background: var(--accent-hover);
    }

    .btn-stop {
      background: var(--danger);
      color: white;
    }

    .btn-stop:not(:disabled):hover {
      background: #dc2626;
    }

    /* Design Philosophy: Balance & Unity
       - Status badge maintains visual consistency
       - Subtle color coding without distraction
       - Minimal animation for active states */
    .status-badge {
      padding: 0.625rem 1.25rem;
      border-radius: var(--radius-full);
      font-weight: 600;
      font-size: 0.85rem;
      display: inline-flex;
      align-items: center;
      gap: 0.5rem;
      border: 1px solid var(--border);
      background: var(--surface);
    }

    .status-badge.idle {
      background: var(--surface);
      color: var(--text-secondary);
      border-color: var(--border);
    }

    .status-badge.running {
      background: var(--success-light);
      color: var(--success);
      border-color: var(--success);
    }

    .status-badge.starting {
      background: var(--warning-light);
      color: var(--warning);
      border-color: var(--warning);
    }

    .status-indicator {
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background: currentColor;
    }

    .status-badge.running .status-indicator {
      animation: pulse 2s ease-in-out infinite;
    }

    @keyframes pulse {
      0%, 100% { opacity: 1; }
      50% { opacity: 0.5; }
    }

    /* Design Philosophy: Gestalt Principles & Cognitive Load
       - Cards grouped visually for quick scanning
       - Consistent spacing creates rhythm
       - No excessive hover effects that distract */
    .stats-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 1rem;
      margin-bottom: 2rem;
    }

    .stat-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      padding: 1.5rem;
      transition: var(--transition);
      box-shadow: var(--shadow-sm);
    }

    .stat-card:hover {
      border-color: var(--accent-light);
      box-shadow: var(--shadow-md);
    }

    .stat-label {
      color: var(--text-secondary);
      font-size: 0.8rem;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      margin-bottom: 0.75rem;
    }

    .stat-value {
      font-size: 2.25rem;
      font-weight: 700;
      color: var(--text-primary);
      line-height: 1;
    }

    /* Design Philosophy: Information Hierarchy
       - Activity log as secondary element
       - Clear visual separation from stats
       - Readable, scannable log entries */
    .log-section {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      padding: 1.5rem;
      box-shadow: var(--shadow-sm);
    }

    .log-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 1rem;
      padding-bottom: 1rem;
      border-bottom: 1px solid var(--border-subtle);
    }

    .log-title {
      color: var(--text-primary);
      font-size: 0.9rem;
      font-weight: 600;
    }

    .clear-btn {
      background: var(--surface);
      color: var(--text-secondary);
      border: 1px solid var(--border);
      padding: 0.5rem 1rem;
      font-size: 0.8rem;
      border-radius: var(--radius-sm);
    }

    .clear-btn:hover {
      background: var(--danger-light);
      color: var(--danger);
      border-color: var(--danger);
    }

    /* Design Philosophy: Readability & Scannability
       - High contrast log for quick scanning
       - Color coding for status without distraction
       - Monospace font for precise alignment */
    #log {
      height: 400px;
      background: var(--bg);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-md);
      padding: 1rem;
      overflow-y: auto;
      font-family: 'Monaco', 'Menlo', 'Courier New', monospace;
      font-size: 0.8rem;
      line-height: 1.8;
      color: var(--text-secondary);
    }

    #log::-webkit-scrollbar {
      width: 10px;
    }

    #log::-webkit-scrollbar-track {
      background: var(--bg);
    }

    #log::-webkit-scrollbar-thumb {
      background: var(--border);
      border-radius: var(--radius-sm);
    }

    #log::-webkit-scrollbar-thumb:hover {
      background: var(--text-tertiary);
    }

    .log-entry {
      padding: 0.5rem 0.75rem;
      margin-bottom: 0.125rem;
      border-radius: var(--radius-sm);
      transition: var(--transition);
    }

    .log-entry:hover {
      background: var(--surface);
    }

    .log-time {
      color: var(--accent);
      font-weight: 600;
      margin-right: 0.75rem;
    }

    .error-msg {
      background: var(--danger-light);
      border-left: 3px solid var(--danger);
      color: var(--danger);
      font-weight: 500;
    }

    .success-msg {
      background: var(--success-light);
      border-left: 3px solid var(--success);
      color: var(--success);
      font-weight: 500;
    }

    /* Design Philosophy: Responsive & Accessible
       - Mobile-first thinking for all devices
       - Touch-friendly targets on mobile
       - Maintains readability at all sizes */
    @media (max-width: 768px) {
      body {
        padding: 1rem;
      }

      h1 {
        font-size: 1.75rem;
      }

      header {
        margin-bottom: 2rem;
        padding-bottom: 1.5rem;
      }

      .header-content {
        flex-direction: column;
        gap: 1.5rem;
      }

      .controls {
        width: 100%;
        flex-direction: column;
      }

      button {
        width: 100%;
        padding: 0.875rem 1.5rem;
      }

      .stats-grid {
        grid-template-columns: 1fr 1fr;
        gap: 0.75rem;
      }

      .stat-value {
        font-size: 2rem;
      }

      #log {
        height: 300px;
      }
    }

    @media (max-width: 480px) {
      .stats-grid {
        grid-template-columns: 1fr;
      }
    }
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div class="header-content">
        <div class="brand">
          <h1>Job Application Agent</h1>
          <p class="subtitle">Automated job applications powered by AI</p>
        </div>
        <div class="controls">
          <button id="start" class="btn-start">Start Agent</button>
          <button id="stop" class="btn-stop" disabled>Stop Agent</button>
          <span id="status" class="status-badge idle">
            <span class="status-indicator"></span>
            Idle
          </span>
        </div>
      </div>
    </header>

    <section class="stats-grid">
      <div class="stat-card">
        <div class="stat-label">
          Jobs Viewed
        </div>
        <div class="stat-value" id="jobs_viewed">0</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">
          Started
        </div>
        <div class="stat-value" id="applications_started">0</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">
          Completed
        </div>
        <div class="stat-value" id="applications_completed">0</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">
          Skipped
        </div>
        <div class="stat-value" id="applications_skipped">0</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">
          Failed
        </div>
        <div class="stat-value" id="applications_failed">0</div>
      </div>
    </section>

    <section class="log-section">
      <div class="log-header">
        <div class="log-title">Live Activity Feed</div>
        <button class="clear-btn" onclick="clearLog()">Clear Log</button>
      </div>
      <div id="log"></div>
    </section>
  </div>

  <script>
    const statusBadge = document.getElementById("status");
    const startBtn = document.getElementById("start");
    const stopBtn = document.getElementById("stop");
    const statIds = ["jobs_viewed","applications_started","applications_completed","applications_skipped","applications_failed"];
    const logBox = document.getElementById("log");

    function clearLog() {
      logBox.innerHTML = '<div class="log-entry"><span class="log-time">--:--:--</span>Log cleared</div>';
    }

    async function post(path) {
      const res = await fetch(path, { method: "POST" });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data.error || "Request failed");
      }
      return res.json();
    }

    startBtn.onclick = async () => {
      startBtn.disabled = true;
      statusBadge.className = "status-badge starting";
      statusBadge.innerHTML = '<span class="status-indicator"></span>Starting...';
      try {
        await post("/start");
      } catch (e) {
        alert('Error: ' + e.message);
        statusBadge.className = "status-badge idle";
        statusBadge.innerHTML = '<span class="status-indicator"></span>Idle';
      } finally {
        startBtn.disabled = false;
      }
    };

    stopBtn.onclick = async () => {
      stopBtn.disabled = true;
      try {
        await post("/stop");
      } catch (e) {
        alert('Error: ' + e.message);
      } finally {
        stopBtn.disabled = false;
      }
    };

    async function poll() {
      try {
        const res = await fetch("/status");
        const data = await res.json();
        const running = data.running;

        if (running) {
          statusBadge.className = "status-badge running";
          statusBadge.innerHTML = '<span class="status-indicator"></span>Running';
        } else {
          statusBadge.className = "status-badge idle";
          statusBadge.innerHTML = '<span class="status-indicator"></span>Idle';
        }

        startBtn.disabled = running;
        stopBtn.disabled = !running;

        statIds.forEach(id => {
          const elem = document.getElementById(id);
          const newVal = data.stats?.[id] ?? 0;
          if (elem.textContent !== String(newVal)) {
            elem.style.transform = 'scale(1.1)';
            elem.textContent = newVal;
            setTimeout(() => elem.style.transform = 'scale(1)', 200);
          }
        });

        const messages = data.messages || [];
        const logHTML = messages.map(m => {
          const isError = m.toLowerCase().includes('error') || m.toLowerCase().includes('failed');
          const isSuccess = m.toLowerCase().includes('success') || m.toLowerCase().includes('completed');
          const className = isError ? 'log-entry error-msg' : isSuccess ? 'log-entry success-msg' : 'log-entry';
          const [time, ...rest] = m.split('  ');
          return `<div class="${className}"><span class="log-time">${time}</span>${rest.join('  ')}</div>`;
        }).join("");

        if (logBox.innerHTML !== logHTML) {
          logBox.innerHTML = logHTML || '<div class="log-entry"><span class="log-time">--:--:--</span>Waiting for activity...</div>';
        }
        logBox.scrollTop = 0;
      } catch (e) {
        statusBadge.className = "status-badge idle";
        statusBadge.innerHTML = '<span class="status-indicator"></span>Offline';
      }
      setTimeout(poll, 800);
    }

    poll();
  </script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
