"""
Main Flask server for OR print utility.
Provides REST API for printing Official Receipts.
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import win32print
import os
from pathlib import Path

from config_manager import ConfigManager
from print_queue import PrintQueue
from print_logger import PrintLogger
from or_formatter import format_or_form, format_calibration_page


app = Flask(__name__)
CORS(app)  # Enable CORS for same-machine browser access

# Initialize components
config_manager = ConfigManager()
logger = PrintLogger()
print_queue = PrintQueue(logger=logger)

# Start queue worker
print_queue.start()


@app.route("/")
def index():
    """Serve main interface."""
    return send_from_directory("web", "index.html")


@app.route("/calibration")
def calibration():
    """Serve calibration page."""
    return send_from_directory("web", "calibration.html")


@app.route("/style.css")
def style():
    """Serve CSS file."""
    return send_from_directory("web", "style.css")


@app.get("/printers")
def list_printers():
    """List all available printers."""
    try:
        printers = [
            p[2] for p in win32print.EnumPrinters(
                win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
            )
        ]
        return jsonify({"ok": True, "printers": printers})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.post("/print")
def print_or():
    """Queue an OR print job."""
    try:
        job = request.get_json(force=True)
        
        if not job:
            return jsonify({"ok": False, "error": "Invalid JSON"}), 400
        
        # Get printer name
        printer = job.get("printer") or config_manager.get("default_printer")
        if not printer:
            return jsonify({"ok": False, "error": "Missing printer name"}), 400
        
        # Get data
        data = job.get("data", {})
        if not data:
            return jsonify({"ok": False, "error": "Missing data"}), 400
        
        # Get calibration settings
        dx = job.get("dx", config_manager.get("dx", 0))
        dy = job.get("dy", config_manager.get("dy", 0))
        cpi = job.get("cpi", config_manager.get("cpi", 10))
        
        # Validate CPI
        if cpi not in [10, 12, 15]:
            cpi = 10
        
        # Calculate total
        total = 0.0
        for item in data.get("lines", []):
            try:
                total += float(item.get("amount", 0))
            except (ValueError, TypeError):
                pass
        
        # Format OR
        payload = format_or_form(data, dx=dx, dy=dy, cpi=cpi)
        
        # Prepare job data for logging
        job_data = {
            "or_no": data.get("or_no", ""),
            "payor": data.get("payor", ""),
            "total": total
        }
        
        # Queue job
        result = print_queue.add_job(printer, payload, job_data)
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.get("/config")
def get_config():
    """Get current configuration."""
    try:
        config = config_manager.get_all()
        # Don't expose full config, just calibration settings
        return jsonify({
            "ok": True,
            "dx": config.get("dx", 0),
            "dy": config.get("dy", 0),
            "cpi": config.get("cpi", 10),
            "default_printer": config.get("default_printer", "")
        })
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.post("/config")
def update_config():
    """Update configuration."""
    try:
        updates = request.get_json(force=True)
        
        if not updates:
            return jsonify({"ok": False, "error": "Invalid JSON"}), 400
        
        # Validate and update
        allowed_keys = ["dx", "dy", "cpi", "default_printer"]
        config_updates = {}
        
        for key in allowed_keys:
            if key in updates:
                value = updates[key]
                if key in ["dx", "dy"]:
                    config_updates[key] = int(value)
                elif key == "cpi":
                    if value in [10, 12, 15]:
                        config_updates[key] = int(value)
                elif key == "default_printer":
                    config_updates[key] = str(value)
        
        if config_updates:
            config_manager.update(config_updates)
            if config_manager.save():
                return jsonify({"ok": True, "config": config_manager.get_all()})
            else:
                return jsonify({"ok": False, "error": "Failed to save config"}), 500
        else:
            return jsonify({"ok": False, "error": "No valid updates"}), 400
            
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.post("/calibration")
def print_calibration():
    """Print calibration test page."""
    try:
        job = request.get_json(force=True) or {}
        
        # Get printer
        printer = job.get("printer") or config_manager.get("default_printer")
        if not printer:
            return jsonify({"ok": False, "error": "Missing printer name"}), 400
        
        # Get calibration settings
        dx = job.get("dx", config_manager.get("dx", 0))
        dy = job.get("dy", config_manager.get("dy", 0))
        cpi = job.get("cpi", config_manager.get("cpi", 10))
        
        # Validate CPI
        if cpi not in [10, 12, 15]:
            cpi = 10
        
        # Format calibration page
        payload = format_calibration_page(dx=dx, dy=dy, cpi=cpi)
        
        # Queue job (use dummy data for logging)
        job_data = {
            "or_no": "CALIBRATION",
            "payor": "Test",
            "total": 0.0
        }
        
        result = print_queue.add_job(printer, payload, job_data)
        return jsonify(result)
        
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.get("/logs")
def get_logs():
    """Get recent print logs."""
    try:
        limit = request.args.get("limit", 100, type=int)
        status = request.args.get("status", None)
        
        logs = logger.get_logs(limit=limit, status=status)
        stats = logger.get_stats()
        
        return jsonify({
            "ok": True,
            "logs": logs,
            "stats": stats
        })
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.get("/queue/status")
def queue_status():
    """Get queue status."""
    try:
        return jsonify({
            "ok": True,
            "queue_size": print_queue.get_queue_size(),
            "is_busy": print_queue.is_busy()
        })
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


if __name__ == "__main__":
    config = config_manager.get_all()
    server_config = config.get("server", {})
    host = server_config.get("host", "127.0.0.1")
    port = server_config.get("port", 9123)
    
    print(f"Starting OR Print Agent on {host}:{port}")
    print(f"Open http://{host}:{port} in your browser")
    
    try:
        app.run(host=host, port=port, debug=False)
    except KeyboardInterrupt:
        print("\nShutting down...")
        print_queue.stop()

