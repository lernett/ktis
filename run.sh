#!/bin/bash
#
# Run script with auto-restart for Simulator IDE
#
# Usage:
#   ./run.sh              # Run with default settings
#   ./run.sh --daemon     # Run in background (daemon mode)
#   ./run.sh --stop       # Stop daemon
#
# Environment variables:
#   PORT=8080             # Server port
#   HOST=0.0.0.0          # Server host
#   LOG_LEVEL=INFO        # Logging level: DEBUG, INFO, WARNING, ERROR
#   RESTART_DELAY=3       # Seconds to wait before restart on crash
#   MAX_RESTARTS=10       # Max restarts before giving up (0 = unlimited)

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# Configuration
PORT="${PORT:-8080}"
HOST="${HOST:-0.0.0.0}"
LOG_LEVEL="${LOG_LEVEL:-INFO}"
RESTART_DELAY="${RESTART_DELAY:-3}"
MAX_RESTARTS="${MAX_RESTARTS:-10}"
NO_BROWSER="${NO_BROWSER:-1}"

PID_FILE="$SCRIPT_DIR/.simulator.pid"
LOG_FILE="$SCRIPT_DIR/simulator.log"

export PORT HOST LOG_LEVEL NO_BROWSER

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1"
}

stop_daemon() {
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        if kill -0 "$PID" 2>/dev/null; then
            log "Stopping daemon (PID: $PID)..."
            kill "$PID"
            rm -f "$PID_FILE"
            log "Stopped"
        else
            log "Daemon not running (stale PID file)"
            rm -f "$PID_FILE"
        fi
    else
        log "No PID file found. Daemon may not be running."
    fi
}

run_server() {
    restart_count=0
    
    while true; do
        log "Starting server (attempt $((restart_count + 1)))..."
        
        # Run the server
        python3 webapp.py 2>&1 | tee -a "$LOG_FILE"
        EXIT_CODE=$?
        
        if [ $EXIT_CODE -eq 0 ]; then
            log "Server stopped normally"
            break
        fi
        
        log "Server crashed with exit code $EXIT_CODE"
        restart_count=$((restart_count + 1))
        
        # Check max restarts
        if [ "$MAX_RESTARTS" -gt 0 ] && [ $restart_count -ge "$MAX_RESTARTS" ]; then
            log "Max restarts ($MAX_RESTARTS) reached. Giving up."
            exit 1
        fi
        
        log "Restarting in $RESTART_DELAY seconds..."
        sleep "$RESTART_DELAY"
    done
}

run_daemon() {
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        if kill -0 "$PID" 2>/dev/null; then
            log "Daemon already running (PID: $PID)"
            exit 1
        fi
    fi
    
    log "Starting daemon..."
    nohup "$0" > /dev/null 2>&1 &
    DAEMON_PID=$!
    echo $DAEMON_PID > "$PID_FILE"
    log "Daemon started (PID: $DAEMON_PID)"
    log "Logs: $LOG_FILE"
}

# Handle arguments
case "${1:-}" in
    --stop)
        stop_daemon
        ;;
    --daemon)
        run_daemon
        ;;
    --help|-h)
        echo "Usage: $0 [--daemon|--stop|--help]"
        echo ""
        echo "Options:"
        echo "  --daemon    Run in background with auto-restart"
        echo "  --stop      Stop background daemon"
        echo "  --help      Show this help"
        echo ""
        echo "Environment variables:"
        echo "  PORT=$PORT"
        echo "  HOST=$HOST"
        echo "  LOG_LEVEL=$LOG_LEVEL"
        echo "  RESTART_DELAY=$RESTART_DELAY"
        echo "  MAX_RESTARTS=$MAX_RESTARTS"
        ;;
    *)
        run_server
        ;;
esac
