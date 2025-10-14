"""
Installation script for ComfyUI Network Guardian
Automatically detects configuration and creates config file
"""

import os
import sys
import json
from pathlib import Path

def detect_comfyui_paths():
    """Auto-detect ComfyUI installation paths"""
    
    # Get the custom_nodes directory (parent of this script)
    custom_nodes_dir = Path(__file__).parent.parent
    comfyui_dir = custom_nodes_dir.parent
    
    return {
        "comfyui_directory": str(comfyui_dir),
        "output_directory": str(comfyui_dir / "output"),
        "input_directory": str(comfyui_dir / "input"),
        "temp_directory": str(comfyui_dir / "temp")
    }

def detect_network_paths():
    """Try to detect network paths in use"""
    network_indicators = []
    
    # Check for common network drives
    if os.name == 'nt':  # Windows
        for letter in 'XYZABCDEFGHIJKLMNOPQRSTUVW':
            drive = f"{letter}:"
            if os.path.exists(drive):
                try:
                    # Try to determine if it's a network drive
                    import win32file
                    drive_type = win32file.GetDriveType(drive + '\\')
                    if drive_type == win32file.DRIVE_REMOTE:
                        network_indicators.append(drive)
                        print(f"✓ Detected network drive: {drive}")
                except:
                    pass
    
    # Add common network indicators
    network_indicators.extend(["\\\\", "/mnt/", "/Volumes/", "smb://", "cifs://", "nfs://"])
    
    return network_indicators

def create_config():
    """Create configuration file with detected settings"""
    
    print("=" * 60)
    print("ComfyUI Network Guardian - Installation")
    print("=" * 60)
    
    paths = detect_comfyui_paths()
    print(f"\n✓ Detected ComfyUI directory: {paths['comfyui_directory']}")
    
    network_indicators = detect_network_paths()
    
    # Create default config
    config = {
        "fallback_directory": str(Path(paths['comfyui_directory']) / "output_temp"),
        "max_retries": 3,
        "retry_delay_seconds": 1,
        "network_indicators": network_indicators,
        "log_to_file": True,
        "verbose": False,
        "enable_network_signal": True,
        "network_signal_port": 8190
    }
    
    # Ask about network signal feature
    print("\n" + "=" * 60)
    print("Network Reconnection Signals (Optional)")
    print("=" * 60)
    print("Network Guardian can receive signals from your server")
    print("when the network reconnects, allowing instant recovery.")
    print("\nRequires server-side setup (see README).")
    
    enable_signal = input("\nEnable network signal listener? [Y/n]: ").strip().lower()
    
    config["enable_network_signal"] = enable_signal != 'n'
    
    if config["enable_network_signal"]:
        port_input = input("Signal port (default 8190): ").strip()
        config["network_signal_port"] = int(port_input) if port_input else 8190
        
        print(f"\n✓ Network signal listener will run on port {config['network_signal_port']}")
        print("⚠ Remember to configure your firewall!")
        print("⚠ See README for server-side setup instructions")
    
    # Display configuration
    print("\n" + "=" * 60)
    print("Configuration Summary:")
    print("=" * 60)
    print(f"Fallback Directory: {config['fallback_directory']}")
    print(f"Max Retries: {config['max_retries']}")
    print(f"Retry Delay: {config['retry_delay_seconds']} seconds")
    print(f"Network Indicators: {', '.join(config['network_indicators'][:3])}...")
    print(f"Logging Enabled: {config['log_to_file']}")
    print(f"Network Signals: {config['enable_network_signal']}")
    if config['enable_network_signal']:
        print(f"Signal Port: {config['network_signal_port']}")
    print("=" * 60)
    
    # Save config
    config_file = Path(__file__).parent / "config.json"
    
    try:
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=2)
        print(f"\n✓ Configuration saved to: {config_file}")
    except Exception as e:
        print(f"\n✗ Failed to save configuration: {e}")
        return False
    
    # Create fallback directory
    fallback_dir = Path(config['fallback_directory'])
    fallback_dir.mkdir(parents=True, exist_ok=True)
    print(f"✓ Created fallback directory: {fallback_dir}")
    
    # Create example file
    example_file = Path(__file__).parent / "config.json.example"
    with open(example_file, 'w') as f:
        example_config = config.copy()
        example_config["_comment"] = "Copy this file to config.json and customize as needed"
        json.dump(example_config, f, indent=2)
    print(f"✓ Created example config: {example_file}")
    
    print("\n" + "=" * 60)
    print("Installation Complete!")
    print("=" * 60)
    print("\nNetwork Guardian will automatically:")
    print("  • Detect network failures")
    print("  • Retry operations 3 times")
    print("  • Save to local fallback if needed")
    print("  • Keep your queue running")
    print("\nNo additional configuration needed!")
    print("Just restart ComfyUI and you're protected! 🛡️")
    print("\nOptional: Add 'Network Guardian Status' node to see statistics")
    print("=" * 60)
    
    return True

if __name__ == "__main__":
    create_config()
