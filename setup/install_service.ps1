# PowerShell script to install OR Print Agent as Windows startup service
# Run with: powershell -ExecutionPolicy Bypass -File setup/install_service.ps1

param(
    [switch]$Uninstall,
    [switch]$Disable
)

$ErrorActionPreference = "Stop"

# Function to check if running as administrator
function Test-Administrator {
    $currentUser = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($currentUser)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

# Get script directory
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectDir = Split-Path -Parent $scriptDir
$taskName = "OR Print Agent"
$pythonExe = "pythonw.exe"
$scriptPath = Join-Path $projectDir "print_agent.py"

Write-Host "OR Print Agent - Service Installer" -ForegroundColor Cyan
Write-Host "====================================" -ForegroundColor Cyan
Write-Host ""

# Check for administrator privileges (only for install, not uninstall/disable)
if (-not $Uninstall -and -not $Disable) {
    if (-not (Test-Administrator)) {
        Write-Host "ERROR: Administrator privileges required!" -ForegroundColor Red
        Write-Host ""
        Write-Host "This script needs administrator rights to create a scheduled task." -ForegroundColor Yellow
        Write-Host ""
        Write-Host "To fix this, run PowerShell as Administrator:" -ForegroundColor Cyan
        Write-Host "  1. Right-click on PowerShell icon" -ForegroundColor White
        Write-Host "  2. Select 'Run as Administrator'" -ForegroundColor White
        Write-Host "  3. Navigate to the project directory:" -ForegroundColor White
        Write-Host "     cd '$projectDir'" -ForegroundColor Gray
        Write-Host "  4. Run the script again:" -ForegroundColor White
        Write-Host "     powershell -ExecutionPolicy Bypass -File setup/install_service.ps1" -ForegroundColor Gray
        Write-Host ""
        Write-Host "Alternatively, you can run the print agent manually without installing:" -ForegroundColor Cyan
        Write-Host "  python print_agent.py" -ForegroundColor Gray
        Write-Host ""
        exit 1
    }
    Write-Host "Running with administrator privileges..." -ForegroundColor Green
    Write-Host ""
}

# Check if uninstalling
if ($Uninstall) {
    Write-Host "Uninstalling task..." -ForegroundColor Yellow
    try {
        $task = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
        if ($task) {
            Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
            Write-Host "Task uninstalled successfully." -ForegroundColor Green
        } else {
            Write-Host "Task not found." -ForegroundColor Yellow
        }
    } catch {
        Write-Host "Error uninstalling task: $_" -ForegroundColor Red
    }
    exit
}

# Check if disabling
if ($Disable) {
    Write-Host "Disabling task..." -ForegroundColor Yellow
    try {
        $task = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
        if ($task) {
            Disable-ScheduledTask -TaskName $taskName
            Write-Host "Task disabled successfully." -ForegroundColor Green
        } else {
            Write-Host "Task not found." -ForegroundColor Yellow
        }
    } catch {
        Write-Host "Error disabling task: $_" -ForegroundColor Red
    }
    exit
}

# Check Python installation
Write-Host "Checking Python installation..." -ForegroundColor Yellow
try {
    $pythonVersion = & $pythonExe --version 2>&1
    Write-Host "Found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Python not found! Please install Python 3.10+ and ensure it's in PATH." -ForegroundColor Red
    Write-Host "You can download Python from: https://www.python.org/downloads/" -ForegroundColor Yellow
    exit 1
}

# Check if script exists
if (-not (Test-Path $scriptPath)) {
    Write-Host "ERROR: print_agent.py not found at: $scriptPath" -ForegroundColor Red
    exit 1
}

# Check requirements
Write-Host "Checking dependencies..." -ForegroundColor Yellow
$requirementsPath = Join-Path $projectDir "requirements.txt"
if (Test-Path $requirementsPath) {
    Write-Host "Installing/updating dependencies..." -ForegroundColor Yellow
    & $pythonExe -m pip install -q -r $requirementsPath
    if ($LASTEXITCODE -ne 0) {
        Write-Host "WARNING: Some dependencies may not have installed correctly." -ForegroundColor Yellow
    } else {
        Write-Host "Dependencies installed successfully." -ForegroundColor Green
    }
} else {
    Write-Host "WARNING: requirements.txt not found. Skipping dependency installation." -ForegroundColor Yellow
}

# Check if task already exists
$existingTask = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if ($existingTask) {
    Write-Host "Task already exists. Updating..." -ForegroundColor Yellow
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
}

# Create scheduled task
Write-Host "Creating scheduled task..." -ForegroundColor Yellow

$action = New-ScheduledTaskAction -Execute $pythonExe -Argument "`"$scriptPath`"" -WorkingDirectory $projectDir
$trigger = New-ScheduledTaskTrigger -AtLogOn
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Highest
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)

try {
    Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description "OR Print Agent - Starts automatically on login"
    Write-Host "Task created successfully!" -ForegroundColor Green
    Write-Host ""
    
    # Try to start the task immediately
    Write-Host "Starting the print agent now..." -ForegroundColor Yellow
    try {
        Start-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 2
        $testConnection = Test-NetConnection -ComputerName 127.0.0.1 -Port 9123 -WarningAction SilentlyContinue -InformationLevel Quiet
        if ($testConnection) {
            Write-Host "Print agent is now running!" -ForegroundColor Green
            Write-Host "You can access it at: http://127.0.0.1:9123" -ForegroundColor Cyan
        } else {
            Write-Host "Task started, but server may need a moment to initialize." -ForegroundColor Yellow
            Write-Host "Check http://127.0.0.1:9123 in a few seconds." -ForegroundColor Cyan
        }
    } catch {
        Write-Host "Note: Task will start automatically on next login." -ForegroundColor Yellow
        Write-Host "To start manually now, run: python print_agent.py" -ForegroundColor Cyan
    }
    
    Write-Host ""
    Write-Host "The OR Print Agent will start automatically when you log in." -ForegroundColor Cyan
    Write-Host ""
    Write-Host "To uninstall: powershell -ExecutionPolicy Bypass -File setup/install_service.ps1 -Uninstall" -ForegroundColor Yellow
    Write-Host "To disable: powershell -ExecutionPolicy Bypass -File setup/install_service.ps1 -Disable" -ForegroundColor Yellow
} catch {
    Write-Host "ERROR: Failed to create task: $_" -ForegroundColor Red
    Write-Host ""
    if (-not (Test-Administrator)) {
        Write-Host "This error occurred because the script is not running as Administrator." -ForegroundColor Yellow
        Write-Host "Please run PowerShell as Administrator and try again." -ForegroundColor Yellow
    } else {
        Write-Host "Unexpected error occurred. Please check:" -ForegroundColor Yellow
        Write-Host "  - Task Scheduler service is running" -ForegroundColor White
        Write-Host "  - You have permissions to create scheduled tasks" -ForegroundColor White
        Write-Host "  - No conflicting task with the same name exists" -ForegroundColor White
    }
    Write-Host ""
    Write-Host "You can still run the print agent manually:" -ForegroundColor Cyan
    Write-Host "  python print_agent.py" -ForegroundColor Gray
    exit 1
}

