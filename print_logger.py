"""
Print job logging system.
Logs all print jobs to CSV file with rotation support.
"""

import csv
import os
from datetime import datetime
from pathlib import Path
import threading


class PrintLogger:
    """Thread-safe logger for print jobs."""
    
    def __init__(self, log_dir: str = "logs", log_file: str = "print_log.csv"):
        """
        Initialize logger.
        
        Args:
            log_dir: Directory for log files
            log_file: Name of log file
        """
        self.log_dir = Path(log_dir)
        self.log_file = self.log_dir / log_file
        self.lock = threading.Lock()
        
        # Create log directory if it doesn't exist
        self.log_dir.mkdir(exist_ok=True)
        
        # Initialize CSV file with headers if it doesn't exist
        if not self.log_file.exists():
            self._write_header()
    
    def _write_header(self):
        """Write CSV header row."""
        with open(self.log_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "timestamp",
                "or_no",
                "payor",
                "total",
                "printer",
                "status",
                "error"
            ])
    
    def log(self, or_no: str, payor: str, total: float, printer: str, 
            status: str = "success", error: str = ""):
        """
        Log a print job.
        
        Args:
            or_no: OR number
            payor: Payor name
            total: Total amount
            printer: Printer name
            status: Status ("success", "error", "queued")
            error: Error message if status is "error"
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        with self.lock:
            with open(self.log_file, "a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    timestamp,
                    or_no,
                    payor,
                    f"{total:.2f}",
                    printer,
                    status,
                    error
                ])
    
    def get_logs(self, limit: int = 100, status: str = None):
        """
        Retrieve recent log entries.
        
        Args:
            limit: Maximum number of entries to return
            status: Filter by status (None for all)
        
        Returns:
            List of dicts with log entries
        """
        if not self.log_file.exists():
            return []
        
        logs = []
        with self.lock:
            try:
                with open(self.log_file, "r", encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    rows = list(reader)
                    
                    # Filter by status if specified
                    if status:
                        rows = [r for r in rows if r.get("status") == status]
                    
                    # Return most recent entries (reverse order)
                    rows.reverse()
                    logs = rows[:limit]
            except Exception as e:
                # If file is corrupted or empty, return empty list
                pass
        
        return logs
    
    def get_stats(self):
        """
        Get statistics about print jobs.
        
        Returns:
            Dict with statistics
        """
        if not self.log_file.exists():
            return {
                "total": 0,
                "success": 0,
                "error": 0,
                "total_amount": 0.0
            }
        
        stats = {
            "total": 0,
            "success": 0,
            "error": 0,
            "total_amount": 0.0
        }
        
        with self.lock:
            try:
                with open(self.log_file, "r", encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        stats["total"] += 1
                        if row.get("status") == "success":
                            stats["success"] += 1
                        elif row.get("status") == "error":
                            stats["error"] += 1
                        
                        try:
                            total = float(row.get("total", 0))
                            stats["total_amount"] += total
                        except (ValueError, TypeError):
                            pass
            except Exception:
                pass
        
        return stats
    
    def rotate_log(self, max_size_mb: int = 10):
        """
        Rotate log file if it exceeds max size.
        
        Args:
            max_size_mb: Maximum file size in MB before rotation
        """
        if not self.log_file.exists():
            return
        
        max_size_bytes = max_size_mb * 1024 * 1024
        
        with self.lock:
            if self.log_file.stat().st_size > max_size_bytes:
                # Create archive filename with timestamp
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                archive_file = self.log_dir / f"print_log_{timestamp}.csv"
                
                # Rename current log to archive
                self.log_file.rename(archive_file)
                
                # Create new log file with header
                self._write_header()

