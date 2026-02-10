"""
Dynamic Config Loader for 7Star Battery Shop
Loads config.py from the application directory at runtime.
This allows users to edit config.py after building without rebuilding the exe.

For --onedir builds:
  - config.py is in the _internal folder next to the exe
  - Edit: dist/7StarBatteryShop/_internal/config.py
"""

import os
import sys


def get_config_path():
    """Get the path to config.py file"""
    if getattr(sys, 'frozen', False):
        # Running as compiled exe (--onedir mode)
        # Check _internal folder first (PyInstaller 5.x+)
        exe_dir = os.path.dirname(sys.executable)
        internal_config = os.path.join(exe_dir, "_internal", "config.py")
        if os.path.exists(internal_config):
            return internal_config
        
        # Fallback: Check _MEIPASS (bundled files location)
        meipass = getattr(sys, '_MEIPASS', None)
        if meipass:
            meipass_config = os.path.join(meipass, "config.py")
            if os.path.exists(meipass_config):
                return meipass_config
        
        # Fallback: Check exe directory directly
        exe_config = os.path.join(exe_dir, "config.py")
        if os.path.exists(exe_config):
            return exe_config
        
        return None
    else:
        # Running as script - config.py in project root
        return os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.py")


def load_config():
    """Load config values from external config.py file"""
    config_path = get_config_path()
    
    # Default values
    config = {
        "SHOP_NAME": "7 Star Battery Shop",
        "SHOP_ADDRESS": "Your Address Here",
        "SHOP_MOBILE": "Your Phone Here",
        "THEME_COLOR": "#1a237e",
        "SECONDARY_COLOR": "#17a2b8"
    }
    
    # Try to load from external file
    if config_path and os.path.exists(config_path):
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Execute the config file to get variables
            local_vars = {}
            exec(content, {}, local_vars)
            
            # Update config with loaded values
            for key in config.keys():
                if key in local_vars:
                    config[key] = local_vars[key]
                    
            print(f"Config loaded from: {config_path}")
        except Exception as e:
            print(f"Warning: Could not load config from {config_path}: {e}")
    else:
        print(f"Warning: config.py not found, using defaults")
    
    return config


# Load config once at import time
_config = load_config()

# Export config values as module-level variables
SHOP_NAME = _config["SHOP_NAME"]
SHOP_ADDRESS = _config["SHOP_ADDRESS"]
SHOP_MOBILE = _config["SHOP_MOBILE"]
THEME_COLOR = _config["THEME_COLOR"]
SECONDARY_COLOR = _config["SECONDARY_COLOR"]
