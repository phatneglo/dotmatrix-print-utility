# OR Print Utility

A local print agent system for printing Official Receipt (AF51) forms to ESC/P compatible dot-matrix printers (Epson LX-310, LQ-310, etc.).

## Features

- **Raw ESC/P Printing**: Direct communication with dot-matrix printers
- **Calibration Tools**: Adjust horizontal (dx) and vertical (dy) offsets to align with pre-printed forms
- **Print Queue**: Background queue with retry logic for reliable printing
- **Print Logging**: CSV-based logging of all print jobs with statistics
- **Web Interface**: Modern HTML/JS interface for printing and calibration
- **Windows Startup**: Automatic startup via Task Scheduler
- **Flexible Configuration**: Supports 10/12/15 CPI, configurable offsets

## Requirements

- Windows 10/11
- Python 3.10 or higher
- Epson dot-matrix printer (LX-310, LQ-310, LQ-2190, or any ESC/P compatible)
- Printer driver installed and configured for continuous/tractor-feed paper

## Installation

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Printer

1. Install the Epson printer driver for your model
2. In Windows **Settings > Printers & scanners**, configure your printer:
   - Paper type: **Continuous / Tractor** (or "FanFold")
   - Paper size: **9.5 x 11** (or closest continuous option)
3. Test print from Notepad to verify driver works

### 3. Start the Print Agent

**Manual start:**
```bash
python print_agent.py
```

**Or install as Windows startup service:**
```powershell
# IMPORTANT: Run PowerShell as Administrator first!
# Right-click PowerShell icon → "Run as Administrator"
powershell -ExecutionPolicy Bypass -File setup/install_service.ps1
```

**Note:** The installation script requires Administrator privileges to create a scheduled task. If you get an "Access is denied" error, you need to run PowerShell as Administrator.

The agent will start on `http://127.0.0.1:9123`

## Usage

### 1. Calibration (First Time Setup)

1. Open `http://127.0.0.1:9123/calibration` in your browser
2. Select your printer
3. Load a blank OR form in the printer
4. Click **"Print Test Page"** to print a calibration page with rulers
5. Compare printed output with your pre-printed form
6. Adjust offsets:
   - **dx (Horizontal)**: Move text left (-) or right (+)
   - **dy (Vertical)**: Move text up (-) or down (+)
7. Print another test page and repeat until aligned
8. Click **"Save Configuration"** to save settings

### 2. Printing Official Receipts

1. Open `http://127.0.0.1:9123` in your browser
2. Select your printer
3. Fill in:
   - OR Number
   - Date
   - Payor name
   - Line items (description and amount)
4. Click **"Print OR"**
5. The job will be queued and printed automatically

### 3. Viewing Print Logs

- The main interface shows recent print logs
- Filter by status (All, Success, Error, Queued)
- View statistics (total prints, success rate, total amount)

## Configuration

Configuration is stored in `config.json`:

```json
{
  "dx": 0,
  "dy": 0,
  "cpi": 10,
  "default_printer": "EPSON LX-310",
  "server": {
    "host": "127.0.0.1",
    "port": 9123
  }
}
```

- **dx**: Horizontal offset (spaces from left)
- **dy**: Vertical offset (blank lines at top)
- **cpi**: Character pitch (10, 12, or 15)
- **default_printer**: Default printer name
- **server**: Flask server host and port

You can update these via the calibration page or by editing `config.json` directly.

## API Endpoints

The print agent provides a REST API:

- `GET /printers` - List available printers
- `POST /print` - Queue OR print job
- `GET /config` - Get current configuration
- `POST /config` - Update configuration
- `POST /calibration` - Print calibration test page
- `GET /logs` - Get print logs (with optional `?status=` and `?limit=` params)
- `GET /queue/status` - Get queue status

### Example: Print OR via API

```javascript
const job = {
  printer: "EPSON LX-310",
  cpi: 10,
  dx: 0,
  dy: 0,
  data: {
    or_no: "2932875",
    date: "2025-01-15",
    payor: "HIGH6 CORP.",
    lines: [
      {desc: "Business tax", amount: 6000},
      {desc: "Mayor's permit fee (BPLO)", amount: 2036}
    ]
  }
};

fetch("http://127.0.0.1:9123/print", {
  method: "POST",
  headers: {"Content-Type": "application/json"},
  body: JSON.stringify(job)
});
```

## Project Structure

```
print-utility/
├── print_agent.py          # Main Flask server
├── print_queue.py          # Queue management
├── print_logger.py         # Logging system
├── escp_commands.py        # ESC/P command library
├── or_formatter.py         # OR layout formatter
├── config_manager.py       # Configuration management
├── config.json             # Configuration file
├── web/
│   ├── index.html          # Main print interface
│   ├── calibration.html    # Calibration tool
│   └── style.css           # UI styling
├── setup/
│   └── install_service.ps1 # Windows startup installer
├── logs/
│   └── print_log.csv       # Print history
└── requirements.txt        # Python dependencies
```

## Troubleshooting

### Printer not found
- Verify printer is installed and shows in Windows Printers & scanners
- Check printer name matches exactly (case-sensitive)
- Use `/printers` endpoint to see available printers

### Print alignment issues
- Use calibration tool to adjust dx/dy offsets
- Ensure paper is loaded correctly in printer
- Check printer settings (paper size, margins)

### Print job fails
- Check printer is online and has paper
- Verify printer driver is working (test from Notepad)
- Check logs in `logs/print_log.csv` for error messages
- Queue will retry up to 3 times automatically

### Agent won't start
- Check Python is installed: `python --version`
- Install dependencies: `pip install -r requirements.txt`
- Check port 9123 is not in use
- Review error messages in console

### Windows startup not working
- **IMPORTANT:** The installer script requires Administrator privileges
- Right-click PowerShell → "Run as Administrator" before running the installer
- If you see "Access is denied", you're not running as Administrator
- Check Task Scheduler for "OR Print Agent" task
- Verify task is enabled (not disabled)
- Check task history in Task Scheduler for errors
- You can still run manually: `python print_agent.py` (no admin needed)

## Character Pitch (CPI) Recommendations

- **10 CPI**: ~70 characters per line (recommended for readability)
- **12 CPI**: ~85 characters per line (more data per line)
- **15 CPI**: ~100 characters per line (maximum density)

For 9.5" × 11" continuous forms (8.5" after tear-off), 10 CPI is typically best.

## Paper Specifications

- **Size**: 11" (length) × 9.5" (width) with side perforations
- **After tear-off**: ~8.5" wide
- **Type**: Continuous carbonless computer form
- **Feed**: Tractor-feed (sprocket holes on sides)

## Security Notes

- The agent binds to `127.0.0.1` only (localhost)
- Only accessible from the same machine
- No authentication required (intended for single-user local use)
- For network access, modify server host in `config.json` (not recommended without additional security)

## Uninstallation

To remove the Windows startup task:

```powershell
powershell -ExecutionPolicy Bypass -File setup/install_service.ps1 -Uninstall
```

To disable without removing:

```powershell
powershell -ExecutionPolicy Bypass -File setup/install_service.ps1 -Disable
```

## License

This project is provided as-is for use with Official Receipt printing systems.

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review print logs in `logs/print_log.csv`
3. Verify printer driver and Windows printer settings
4. Test with calibration page to isolate alignment issues

