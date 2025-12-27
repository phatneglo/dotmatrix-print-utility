"""
Print queue management with background worker thread.
Handles queuing and printing jobs with retry logic.
"""

import queue
import threading
import time
import win32print
import win32api
from print_logger import PrintLogger


class PrintQueue:
    """Thread-safe print queue with background worker."""
    
    def __init__(self, logger: PrintLogger = None):
        """
        Initialize print queue.
        
        Args:
            logger: PrintLogger instance for logging
        """
        self.job_queue = queue.Queue()
        self.worker_thread = None
        self.is_running = False
        self.logger = logger or PrintLogger()
        self.lock = threading.Lock()
        self.current_printer = None
        self.retry_delay = 2  # seconds between retries
        self.max_retries = 3
    
    def start(self):
        """Start the background worker thread."""
        if self.is_running:
            return
        
        self.is_running = True
        self.worker_thread = threading.Thread(target=self._worker, daemon=True)
        self.worker_thread.start()
    
    def stop(self):
        """Stop the background worker thread."""
        self.is_running = False
        if self.worker_thread:
            self.job_queue.put(None)  # Signal to stop
            self.worker_thread.join(timeout=5)
    
    def add_job(self, printer_name: str, payload: bytes, job_data: dict):
        """
        Add a print job to the queue.
        
        Args:
            printer_name: Name of printer
            payload: ESC/P bytes to print
            job_data: Dict with or_no, payor, total for logging
        
        Returns:
            dict: {"ok": True, "queued": True} or error dict
        """
        try:
            job = {
                "printer": printer_name,
                "payload": payload,
                "data": job_data,
                "retries": 0
            }
            self.job_queue.put(job)
            
            # Log queued status
            self.logger.log(
                or_no=job_data.get("or_no", ""),
                payor=job_data.get("payor", ""),
                total=job_data.get("total", 0.0),
                printer=printer_name,
                status="queued"
            )
            
            return {"ok": True, "queued": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}
    
    def _worker(self):
        """Background worker that processes print jobs."""
        while self.is_running:
            try:
                # Get job from queue (blocking with timeout)
                try:
                    job = self.job_queue.get(timeout=1)
                except queue.Empty:
                    continue
                
                # None is a stop signal
                if job is None:
                    break
                
                # Process the job
                self._process_job(job)
                
            except Exception as e:
                # Log error but continue processing
                if self.logger:
                    self.logger.log(
                        or_no="",
                        payor="",
                        total=0.0,
                        printer="",
                        status="error",
                        error=f"Queue worker error: {str(e)}"
                    )
    
    def _process_job(self, job: dict):
        """
        Process a single print job with retry logic.
        
        Args:
            job: Job dict with printer, payload, data, retries
        """
        printer_name = job["printer"]
        payload = job["payload"]
        job_data = job["data"]
        retries = job.get("retries", 0)
        
        try:
            # Attempt to print
            self._raw_print(printer_name, payload, f"OR_{job_data.get('or_no', 'UNKNOWN')}")
            
            # Success - log it
            self.logger.log(
                or_no=job_data.get("or_no", ""),
                payor=job_data.get("payor", ""),
                total=job_data.get("total", 0.0),
                printer=printer_name,
                status="success"
            )
            
        except Exception as e:
            error_msg = str(e)
            
            # Check if we should retry
            if retries < self.max_retries:
                # Retry after delay
                time.sleep(self.retry_delay)
                job["retries"] = retries + 1
                self.job_queue.put(job)  # Re-queue for retry
            else:
                # Max retries reached - log error
                self.logger.log(
                    or_no=job_data.get("or_no", ""),
                    payor=job_data.get("payor", ""),
                    total=job_data.get("total", 0.0),
                    printer=printer_name,
                    status="error",
                    error=error_msg
                )
    
    def _raw_print(self, printer_name: str, payload: bytes, job_name: str = "OR_PRINT"):
        """
        Send raw bytes to printer using Windows API.
        
        Args:
            printer_name: Name of printer
            payload: Raw bytes to print
            job_name: Name for print job
        
        Raises:
            Exception: If printing fails
        """
        hPrinter = None
        try:
            # Open printer
            hPrinter = win32print.OpenPrinter(printer_name)
            
            # Start document
            hJob = win32print.StartDocPrinter(hPrinter, 1, (job_name, None, "RAW"))
            
            try:
                # Start page
                win32print.StartPagePrinter(hPrinter)
                
                # Write data
                win32print.WritePrinter(hPrinter, payload)
                
                # End page
                win32print.EndPagePrinter(hPrinter)
            finally:
                # End document
                win32print.EndDocPrinter(hPrinter)
                
        except Exception as e:
            # Re-raise to be handled by caller
            raise Exception(f"Print error: {str(e)}")
        finally:
            # Close printer handle
            if hPrinter:
                try:
                    win32print.ClosePrinter(hPrinter)
                except:
                    pass
    
    def get_queue_size(self):
        """Get current queue size."""
        return self.job_queue.qsize()
    
    def is_busy(self):
        """Check if queue has pending jobs."""
        return self.job_queue.qsize() > 0

