import winreg
import os
import subprocess
from datetime import datetime
from pathlib import Path
from core.utils import is_admin

# Common safe locations to check for empty or invalid keys
TARGET_ROOTS = [
    (winreg.HKEY_CURRENT_USER, r"Software"),
]

def backup_registry(log_callback=None):
    """Export the HKCU\\Software hive as a backup before modifying."""
    backup_dir = Path.home() / "Documents" / "RoboVAI_Backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = backup_dir / f"registry_backup_{timestamp}.reg"
    
    if log_callback:
        log_callback(f"Backing up Registry to: {backup_file} ...")
        
    cmd = f'reg export "HKCU\\Software" "{backup_file}" /y'
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    
    if result.returncode == 0:
        if log_callback: log_callback("Registry backup completed.")
        return True, str(backup_file)
    else:
        if log_callback: log_callback(f"Registry backup failed: {result.stderr}")
        return False, result.stderr

def scan_registry(log_callback=None, progress_callback=None):
    """Scan TARGET_ROOTS for empty keys. Returns a list of full paths to empty keys."""
    empty_keys = []
    
    for root_hkey, subkey_path in TARGET_ROOTS:
        try:
            with winreg.OpenKey(root_hkey, subkey_path, 0, winreg.KEY_READ) as k:
                num_subkeys, _, _ = winreg.QueryInfoKey(k)
                if log_callback:
                    log_callback(f"Scanning {subkey_path} ({num_subkeys} subkeys)...")
                    
                for i in range(num_subkeys):
                    try:
                        sub_name = winreg.EnumKey(k, i)
                        full_path = f"{subkey_path}\\{sub_name}"
                        
                        # Check if this subkey is empty
                        with winreg.OpenKey(root_hkey, full_path, 0, winreg.KEY_READ) as sk:
                            sk_subs, sk_vals, _ = winreg.QueryInfoKey(sk)
                            if sk_subs == 0 and sk_vals == 0:
                                empty_keys.append((root_hkey, full_path))
                    except OSError:
                        pass
                        
                    if progress_callback and i % 10 == 0:
                        progress_callback(i + 1, num_subkeys)
        except Exception as e:
            if log_callback: log_callback(f"Failed to access {subkey_path}: {e}")
            
    if progress_callback:
         progress_callback(1, 1)
         
    return empty_keys

def clean_registry(keys_to_clean, log_callback=None, progress_callback=None):
    """Delete the specified empty keys."""
    if not is_admin():
        return False, "Administrator required to modify registry."
        
    success_count = 0
    total = len(keys_to_clean)
    
    for i, (root_hkey, full_path) in enumerate(keys_to_clean):
        try:
            winreg.DeleteKey(root_hkey, full_path)
            success_count += 1
            if log_callback:
                log_callback(f"Deleted: HKCU\\{full_path}")
        except Exception as e:
            if log_callback:
                log_callback(f"Failed to delete {full_path}: {e}")
                
        if progress_callback:
            progress_callback(i+1, total)
            
    return True, f"تم تنظيف {success_count} ملفات رجستري فارغة بنجاح."
