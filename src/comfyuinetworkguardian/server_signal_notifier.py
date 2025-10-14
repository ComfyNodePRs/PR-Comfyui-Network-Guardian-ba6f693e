"""
Server-side network notifier for ComfyUI Network Guardian

Run this on your Linux/NAS server to notify clients when network reconnects.

Setup:
1. Edit CLIENT_IPS and INTERFACE below
2. Run: python3 server_signal_notifier.py
   Or install as systemd service (see README)
"""

import socket
import time
import subprocess
import sys
from pathlib import Path

# ===== CONFIGURATION =====
CLIENT_IPS = [
    # "192.168.1.100",  # Add your Windows PC IP(s) here
]
SIGNAL_PORT = 8190
CHECK_INTERVAL = 30  # seconds
INTERFACE = "eth0"  # Your network interface (check with: ip link)
# =========================

def log(message):
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {message}")
    sys.stdout.flush()

def check_interface_up():
    """Check if network interface is up"""
    try:
        result = subprocess.run(
            ["ip", "link", "show", INTERFACE],
            capture_output=True,
            text=True
        )
        return "state UP" in result.stdout
    except:
        return False

def send_reconnect_signal(client_ip):
    """Send RECONNECT signal to client"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        sock.connect((client_ip, SIGNAL_PORT))
        sock.sendall(b"RECONNECT\n")
        sock.close()
        log(f"✓ Sent reconnect signal to {client_ip}")
        return True
    except Exception as e:
        log(f"✗ Failed to send signal to {client_ip}: {e}")
        return False

def main():
    if not CLIENT_IPS:
        log("ERROR: CLIENT_IPS is empty! Please edit this script and add client IP addresses.")
        sys.exit(1)
    
    log("=== ComfyUI Network Signal Notifier ===")
    log(f"Monitoring interface: {INTERFACE}")
    log(f"Client IPs: {', '.join(CLIENT_IPS)}")
    log(f"Signal port: {SIGNAL_PORT}")
    log(f"Check interval: {CHECK_INTERVAL}s")
    
    was_down = False
    
    while True:
        is_up = check_interface_up()
        
        if is_up:
            if was_down:
                log("!!! Network interface is back UP")
                time.sleep(5)  # Wait for network to stabilize
                
                log("Sending reconnect signals to clients...")
                for client_ip in CLIENT_IPS:
                    send_reconnect_signal(client_ip)
                
                was_down = False
        else:
            if not was_down:
                log("!!! Network interface is DOWN")
                was_down = True
        
        time.sleep(CHECK_INTERVAL)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log("\nShutting down...")
        sys.exit(0)
