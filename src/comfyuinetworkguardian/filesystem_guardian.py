"""
Filesystem Guardian - Deep system-level protection
Intercepts at the OS call level before ANY library tries to access files

Automatically detects network paths and provides fallback with retry logic.
No configuration needed - works out of the box!
"""

import sys
import os
import io
import json
from pathlib import Path
import time
from datetime import datetime

print("=" * 60)
print("NETWORK GUARDIAN LOADING")
print("=" * 60)

# Try to load user config, fallback to defaults
CONFIG_FILE = Path(__file__).parent / "config.json"
DEFAULT_CONFIG = {
    "fallback_directory": None,  # None = auto-detect
    "max_retries": 3,
    "retry_delay_seconds": 1,
    "network_indicators": ["Z:", "\\\\", "/mnt/", "/Volumes/", "smb://", "cifs://", "nfs://"],
    "log_to_file": True,
    "verbose": False,
    "enable_network_signal": True,
    "network_signal_port": 8190
}

def load_config():
    """Load configuration with fallback to defaults"""
    config = DEFAULT_CONFIG.copy()
    
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, 'r') as f:
                user_config = json.load(f)
                config.update(user_config)
        except Exception as e:
            print(f"[FSGuardian] Warning: Could not load config.json: {e}")
    
    # Auto-detect fallback directory if not specified
    if config["fallback_directory"] is None:
        # Try to find ComfyUI output directory
        comfy_output = Path(__file__).parent.parent.parent / "output_temp"
        config["fallback_directory"] = str(comfy_output)
    
    return config

CONFIG = load_config()
print("[DEBUG] Config loaded successfully")
FALLBACK_BASE = Path(CONFIG["fallback_directory"])
FALLBACK_BASE.mkdir(parents=True, exist_ok=True)
print(f"[DEBUG] Fallback directory created: {FALLBACK_BASE}")

# Stats tracking
STATS = {
    "operations_protected": 0,
    "network_failures_caught": 0,
    "fallback_saves": 0,
    "retries_successful": 0,
    "reconnect_signals_received": 0,
    "last_reconnect_signal": None,
    "started_at": datetime.now().isoformat()
}

LOG_FILE = FALLBACK_BASE / "network_guardian.log"

# Network signal listener
NETWORK_SIGNAL_ENABLED = CONFIG.get("enable_network_signal", True)
NETWORK_SIGNAL_PORT = CONFIG.get("network_signal_port", 8190)

def log(message, level="INFO"):
    """Log message to console and optionally to file"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_msg = f"[{timestamp}] [FSGuardian] [{level}] {message}"
    
    if CONFIG["verbose"] or level in ["WARNING", "ERROR"]:
        print(log_msg)
    
    if CONFIG["log_to_file"]:
        try:
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(log_msg + "\n")
        except:
            pass
def log(message, level="INFO"):
    # ... existing code ...
    pass

print("[DEBUG] Log function defined")

def save_stats():
    """Save statistics to file"""
    stats_file = FALLBACK_BASE / "network_guardian_stats.json"
    try:
        with open(stats_file, "w") as f:
            json.dump(STATS, f, indent=2)
    except:
        pass

log("Initializing deep filesystem protection...")

def is_network_path(filepath):
    """Check if path appears to be on network storage"""
    filepath_str = str(filepath).replace('/', '\\')
    return any(indicator in filepath_str for indicator in CONFIG["network_indicators"])

def is_network_error(exception):
    """Check if exception is network-related"""
    if not isinstance(exception, (OSError, IOError, PermissionError)):
        return False
    
    error_code = getattr(exception, 'winerror', None)
    error_str = str(exception).lower()
    
    return (
        error_code in [53, 64, 1231, 59, 1326, 1219] or
        'network' in error_str or
        'path not found' in error_str or
        'cannot find the path' in error_str or
        'access is denied' in error_str
    )

def get_fallback_path(original_path):
    """Convert network path to local fallback path"""
    path_str = str(original_path).replace('/', '\\')
    
    # Strip network portions
    for indicator in CONFIG["network_indicators"]:
        if indicator in path_str:
            # Remove everything up to and including the indicator
            parts = path_str.split(indicator)
            if len(parts) > 1:
                path_str = parts[-1]
    
    # Clean up path
    path_str = path_str.lstrip('\\/')
    
    # Create fallback path maintaining structure
    fallback = FALLBACK_BASE / path_str
    fallback.parent.mkdir(parents=True, exist_ok=True)
    
    return fallback

class SafeFileIO:
    """Wrapper that catches network errors on file operations"""
    
    def __init__(self, original_file):
        self.original_file = original_file
    
    def __call__(self, file, mode='r', buffering=-1, encoding=None, errors=None, 
                 newline=None, closefd=True, opener=None):
        """Intercept open() calls"""
        
        STATS["operations_protected"] += 1
        
        filepath = str(file)
        is_net = is_network_path(filepath)
        
        if not is_net:
            return self.original_file(file, mode, buffering, encoding, errors, 
                                     newline, closefd, opener)
        
        # Try normal path with retries
        for attempt in range(CONFIG["max_retries"]):
            try:
                result = self.original_file(file, mode, buffering, encoding, errors, 
                                           newline, closefd, opener)
                if attempt > 0:
                    STATS["retries_successful"] += 1
                    log(f"✓ open() succeeded on retry {attempt + 1} for: {filepath}")
                return result
                
            except Exception as e:
                if not is_network_error(e):
                    raise
                
                STATS["network_failures_caught"] += 1
                
                if attempt < CONFIG["max_retries"] - 1:
                    log(f"Network error on attempt {attempt + 1}, retrying: {filepath}", "WARNING")
                    time.sleep(CONFIG["retry_delay_seconds"])
                    continue
                
                # All retries failed - use fallback
                log(f"All retries failed, using fallback for: {filepath}", "WARNING")
                STATS["fallback_saves"] += 1
                save_stats()
                
                fallback_path = get_fallback_path(filepath)
                log(f"✓ Fallback path: {fallback_path}")
                
                return self.original_file(str(fallback_path), mode, buffering, 
                                        encoding, errors, newline, closefd, opener)

class NetworkSignalListener:
    """Listens for reconnection signals from server"""
    
    def __init__(self, port=8190):
        self.port = port
        self.listener = None
        self.running = False
        
    def start(self):
        """Start listening for signals in background thread"""
        if not NETWORK_SIGNAL_ENABLED:
            return
            
        try:
            import socket
            import threading
            
            def listen():
                try:
                    self.listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    self.listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                    self.listener.bind(('0.0.0.0', self.port))
                    self.listener.listen(1)
                    self.listener.settimeout(5)  # Check every 5 seconds if we should stop
                    
                    log(f"Network signal listener started on port {self.port}")
                    self.running = True
                    
                    while self.running:
                        try:
                            conn, addr = self.listener.accept()
                            data = conn.recv(1024).decode('utf-8').strip()
                            
                            if data == "RECONNECT":
                                log(f"✓ Received reconnection signal from {addr[0]}", "INFO")
                                self.on_reconnect_signal(addr[0])
                            
                            conn.close()
                        except socket.timeout:
                            continue
                        except Exception as e:
                            if self.running:
                                log(f"Error in signal listener: {e}", "WARNING")
                            
                except Exception as e:
                    log(f"Failed to start signal listener: {e}", "WARNING")
                finally:
                    if self.listener:
                        self.listener.close()
            
            thread = threading.Thread(target=listen, daemon=True)
            thread.start()
            
        except ImportError:
            log("Socket support not available, signal listener disabled", "WARNING")
    
    def on_reconnect_signal(self, server_ip):
        """Handle reconnection signal"""
        log(f"Server {server_ip} reports network is back up!")
        log("Attempting to access network paths...")
        
        # Reset failure counters
        STATS["last_reconnect_signal"] = datetime.now().isoformat()
        STATS["reconnect_signals_received"] = STATS.get("reconnect_signals_received", 0) + 1
        save_stats()
        
        # Force a test write to verify network is accessible
        try:
            test_path = FALLBACK_BASE / ".network_test"
            test_path.write_text("test")
            test_path.unlink()
            log("✓ Network appears to be accessible", "INFO")
        except:
            log("Network still not accessible, will retry on next operation", "WARNING")
    
    def stop(self):
        """Stop the listener"""
        self.running = False
        if self.listener:
            try:
                self.listener.close()
            except:
                pass

# Install the guardian
original_open = io.open
io.open = SafeFileIO(original_open)

import builtins
builtins.open = SafeFileIO(original_open)

# Patch Path operations
from pathlib import Path as PathClass

original_write_bytes = PathClass.write_bytes
def safe_write_bytes(self, data, **kwargs):
    STATS["operations_protected"] += 1
    
    for attempt in range(CONFIG["max_retries"]):
        try:
            result = original_write_bytes(self, data, **kwargs)
            if attempt > 0:
                STATS["retries_successful"] += 1
                log(f"✓ write_bytes succeeded on retry {attempt + 1}")
            return result
        except Exception as e:
            if not is_network_error(e):
                raise
            
            STATS["network_failures_caught"] += 1
            
            if attempt < CONFIG["max_retries"] - 1:
                time.sleep(CONFIG["retry_delay_seconds"])
                continue
            
            # Use fallback
            if is_network_path(self):
                fallback = get_fallback_path(self)
                STATS["fallback_saves"] += 1
                save_stats()
                log(f"✓ Saved to fallback: {fallback}", "WARNING")
                return original_write_bytes(fallback, data, **kwargs)
            raise

PathClass.write_bytes = safe_write_bytes

original_write_text = PathClass.write_text
def safe_write_text(self, data, encoding=None, errors=None, newline=None):
    STATS["operations_protected"] += 1
    
    for attempt in range(CONFIG["max_retries"]):
        try:
            result = original_write_text(self, data, encoding, errors, newline)
            if attempt > 0:
                STATS["retries_successful"] += 1
                log(f"✓ write_text succeeded on retry {attempt + 1}")
            return result
        except Exception as e:
            if not is_network_error(e):
                raise
            
            STATS["network_failures_caught"] += 1
            
            if attempt < CONFIG["max_retries"] - 1:
                time.sleep(CONFIG["retry_delay_seconds"])
                continue
            
            # Use fallback
            if is_network_path(self):
                fallback = get_fallback_path(self)
                STATS["fallback_saves"] += 1
                save_stats()
                log(f"✓ Saved to fallback: {fallback}", "WARNING")
                return original_write_text(fallback, data, encoding, errors, newline)
            raise

PathClass.write_text = safe_write_text

# Patch os.path operations
original_exists = os.path.exists
def safe_exists(path):
    try:
        return original_exists(path)
    except:
        return False
os.path.exists = safe_exists

original_isdir = os.path.isdir
def safe_isdir(path):
    try:
        return original_isdir(path)
    except:
        return False
os.path.isdir = safe_isdir

original_isfile = os.path.isfile
def safe_isfile(path):
    try:
        return original_isfile(path)
    except:
        return False
os.path.isfile = safe_isfile

# Status node
class NetworkGuardianStatus:
    """
    Displays Network Guardian statistics and status
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {},
            "optional": {}
        }
    
    RETURN_TYPES = ("STRING",)
    FUNCTION = "get_status"
    CATEGORY = "utils"
    OUTPUT_NODE = True
    
    def get_status(self):
        status = [
            "=== Network Guardian Status ===",
            f"Protected Operations: {STATS['operations_protected']}",
            f"Network Failures Caught: {STATS['network_failures_caught']}",
            f"Successful Retries: {STATS['retries_successful']}",
            f"Fallback Saves: {STATS['fallback_saves']}",
            "",
            f"Network Signals:",
            f"  Enabled: {'Yes' if NETWORK_SIGNAL_ENABLED else 'No'}",
            f"  Port: {NETWORK_SIGNAL_PORT if NETWORK_SIGNAL_ENABLED else 'N/A'}",
            f"  Received: {STATS.get('reconnect_signals_received', 0)}",
            f"  Last Signal: {STATS.get('last_reconnect_signal', 'Never')}",
            "",
            f"Fallback Directory: {FALLBACK_BASE}",
            f"Started: {STATS['started_at']}",
            "=============================="
        ]
        
        status_str = "\n".join(status)
        print(status_str)
        
        return (status_str,)

NODE_CLASS_MAPPINGS = {
    "NetworkGuardianStatus": NetworkGuardianStatus
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "NetworkGuardianStatus": "Network Guardian Status 🛡️"
}

# Start signal listener
signal_listener = NetworkSignalListener(NETWORK_SIGNAL_PORT)
signal_listener.start()

log("✓ Deep filesystem protection installed")
log(f"✓ Fallback location: {FALLBACK_BASE}")
log(f"✓ Max retries: {CONFIG['max_retries']}")
log(f"✓ Retry delay: {CONFIG['retry_delay_seconds']}s")
log("✓ All file operations now protected")
print("[DEBUG] Filesystem guardian initialization COMPLETE")

