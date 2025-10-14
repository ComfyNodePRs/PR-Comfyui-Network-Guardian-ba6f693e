# Network Guardian Companion Tools

Scripts and utilities to work alongside Network Guardian for complete network storage management.

## 🔄 Auto-Sync Scripts

### Windows - PowerShell Auto-Sync

```powershell
# save as: sync-guardian-outputs.ps1

$SOURCE = "C:\ComfyUI\output_temp"
$DEST = "Z:\ComfyUI\output"
$LOG = "C:\ComfyUI\sync.log"

function Write-Log {
    param($Message)
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    "$timestamp - $Message" | Tee-Object -FilePath $LOG -Append
}

Write-Log "Starting sync operation..."

if (Test-Path $SOURCE) {
    $files = Get-ChildItem -Path $SOURCE -Recurse -File
    
    if ($files.Count -gt 0) {
        Write-Log "Found $($files.Count) files to sync"
        
        try {
            robocopy $SOURCE $DEST /E /MOVE /R:3 /W:5 /LOG+:$LOG
            Write-Log "Sync completed successfully"
        } catch {
            Write-Log "ERROR: Sync failed - $_"
        }
    } else {
        Write-Log "No files to sync"
    }
} else {
    Write-Log "ERROR: Source directory not found"
}
```

**Run every 5 minutes:**
```powershell
# Create scheduled task
$action = New-ScheduledTaskAction -Execute "PowerShell.exe" -Argument "-File C:\ComfyUI\sync-guardian-outputs.ps1"
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 5)
Register-ScheduledTask -TaskName "ComfyUI Guardian Sync" -Action $action -Trigger $trigger
```

### Linux - Bash Auto-Sync

```bash
#!/bin/bash
# save as: sync-guardian-outputs.sh

SOURCE="/home/user/ComfyUI/output_temp"
DEST="/mnt/nas/ComfyUI/output"
LOG="/home/user/ComfyUI/sync.log"

log() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" | tee -a "$LOG"
}

log "Starting sync operation..."

if [ -d "$SOURCE" ]; then
    FILE_COUNT=$(find "$SOURCE" -type f | wc -l)
    
    if [ "$FILE_COUNT" -gt 0 ]; then
        log "Found $FILE_COUNT files to sync"
        
        rsync -av --remove-source-files "$SOURCE/" "$DEST/" >> "$LOG" 2>&1
        
        if [ $? -eq 0 ]; then
            log "Sync completed successfully"
            # Remove empty directories
            find "$SOURCE" -type d -empty -delete
        else
            log "ERROR: Sync failed"
        fi
    else
        log "No files to sync"
    fi
else
    log "ERROR: Source directory not found"
fi
```

**Add to crontab:**
```bash
chmod +x sync-guardian-outputs.sh
crontab -e
# Add: */5 * * * * /home/user/ComfyUI/sync-guardian-outputs.sh
```

### macOS - Zsh Auto-Sync

```zsh
#!/bin/zsh
# save as: sync-guardian-outputs.zsh

SOURCE="$HOME/ComfyUI/output_temp"
DEST="/Volumes/NAS/ComfyUI/output"
LOG="$HOME/ComfyUI/sync.log"

log() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" | tee -a "$LOG"
}

log "Starting sync operation..."

if [[ -d "$SOURCE" ]]; then
    FILE_COUNT=$(find "$SOURCE" -type f | wc -l | tr -d ' ')
    
    if [[ "$FILE_COUNT" -gt 0 ]]; then
        log "Found $FILE_COUNT files to sync"
        
        rsync -av --remove-source-files "$SOURCE/" "$DEST/" >> "$LOG" 2>&1
        
        if [[ $? -eq 0 ]]; then
            log "Sync completed successfully"
            find "$SOURCE" -type d -empty -delete
        else
            log "ERROR: Sync failed"
        fi
    else
        log "No files to sync"
    fi
else
    log "ERROR: Source directory not found"
fi
```

**Add to launchd:**
```xml
<!-- save as: ~/Library/LaunchAgents/com.comfyui.guardian.sync.plist -->
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.comfyui.guardian.sync</string>
    <key>ProgramArguments</key>
    <array>
        <string>/bin/zsh</string>
        <string>/Users/YOU/ComfyUI/sync-guardian-outputs.zsh</string>
    </array>
    <key>StartInterval</key>
    <integer>300</integer>
    <key>RunAtLoad</key>
    <true/>
</dict>
</plist>
```

```bash
launchctl load ~/Library/LaunchAgents/com.comfyui.guardian.sync.plist
```

## 📊 Network Monitor Script

Monitor network health and get alerts:

```python
#!/usr/bin/env python3
# save as: network-monitor.py

import os
import time
import smtplib
from email.mime.text import MIMEText
from pathlib import Path

# Configuration
NETWORK_PATH = "/mnt/nas"  # Your network path
CHECK_INTERVAL = 60  # seconds
ALERT_EMAIL = "you@example.com"
SMTP_SERVER = "smtp.gmail.com"
SMTP_USER = "alerts@example.com"
SMTP_PASS = "your_password"

def check_network():
    """Check if network path is accessible"""
    try:
        test_file = Path(NETWORK_PATH) / ".health_check"
        test_file.touch()
        test_file.unlink()
        return True
    except:
        return False

def send_alert(message):
    """Send email alert"""
    msg = MIMEText(message)
    msg['Subject'] = 'ComfyUI Network Alert'
    msg['From'] = SMTP_USER
    msg['To'] = ALERT_EMAIL
    
    try:
        with smtplib.SMTP(SMTP_SERVER, 587) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.send_message(msg)
    except:
        print(f"Failed to send alert: {message}")

def main():
    print("Network Monitor started...")
    was_down = False
    
    while True:
        is_up = check_network()
        
        if not is_up and not was_down:
            print("⚠️  Network is DOWN")
            send_alert("Network path is no longer accessible!")
            was_down = True
        elif is_up and was_down:
            print("✓ Network is back UP")
            send_alert("Network path has been restored!")
            was_down = False
        
        time.sleep(CHECK_INTERVAL)

if __name__ == "__main__":
    main()
```

## 🔔 Desktop Notifications

### Windows Toast Notification

```powershell
# Add to sync script
Add-Type -AssemblyName System.Windows.Forms
$notification = New-Object System.Windows.Forms.NotifyIcon
$notification.Icon = [System.Drawing.SystemIcons]::Information
$notification.Visible = $true
$notification.ShowBalloonTip(5000, "ComfyUI Guardian", "Synced $($files.Count) files", [System.Windows.Forms.ToolTipIcon]::Info)
```

### Linux Notification

```bash
# Add to sync script
notify-send "ComfyUI Guardian" "Synced $FILE_COUNT files"
```

### macOS Notification

```zsh
# Add to sync script
osascript -e "display notification \"Synced $FILE_COUNT files\" with title \"ComfyUI Guardian\""
```

## 📈 Statistics Dashboard

Simple HTML dashboard for monitoring:

```html
<!DOCTYPE html>
<html>
<head>
    <title>Network Guardian Dashboard</title>
    <style>
        body { font-family: Arial; max-width: 800px; margin: 50px auto; }
        .stat { padding: 20px; margin: 10px; background: #f0f0f0; border-radius: 5px; }
        .stat h3 { margin: 0 0 10px 0; }
        .stat .value { font-size: 2em; font-weight: bold; color: #007bff; }
    </style>
</head>
<body>
    <h1>🛡️ Network Guardian Dashboard</h1>
    <div id="stats"></div>
    <script>
        async function loadStats() {
            const response = await fetch('output_temp/network_guardian_stats.json');
            const stats = await response.json();
            
            document.getElementById('stats').innerHTML = `
                <div class="stat">
                    <h3>Protected Operations</h3>
                    <div class="value">${stats.operations_protected}</div>
                </div>
                <div class="stat">
                    <h3>Network Failures Caught</h3>
                    <div class="value">${stats.network_failures_caught}</div>
                </div>
                <div class="stat">
                    <h3>Successful Retries</h3>
                    <div class="value">${stats.retries_successful}</div>
                </div>
                <div class="stat">
                    <h3>Fallback Saves</h3>
                    <div class="value">${stats.fallback_saves}</div>
                </div>
            `;
        }
        
        loadStats();
        setInterval(loadStats, 5000);
    </script>
</body>
</html>
```

Save to `ComfyUI/guardian-dashboard.html` and open in browser.

---

These tools complement Network Guardian for complete network storage management!
