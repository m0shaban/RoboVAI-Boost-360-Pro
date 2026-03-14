import os
import shutil
import subprocess
from core.utils import is_admin

def move_program(src, dest, log_callback=None):
    """
    Move a program from src to dest, then create a directory junction 
    at src pointing to dest. Requires Admin privileges.
    Returns (success_bool, message)
    """
    if not src or not dest:
        return False, "Please provide both source and destination paths."
        
    if not os.path.exists(src):
        return False, f"Source path does not exist: {src}"
        
    if os.path.exists(dest) and os.listdir(dest):
        return False, "Destination path must be an empty folder or not exist yet."
        
    if not is_admin():
        return False, "Administrator privileges are required for this operation."
        
    try:
        if log_callback:
            log_callback(f"Started moving from {src} to {dest}...")
            log_callback("Copying files (this may take a while)...")
            
        shutil.copytree(src, dest, dirs_exist_ok=True)
        
        if log_callback:
            log_callback("Copied successfully. Deleting original folder...")
            
        shutil.rmtree(src)
        
        if log_callback:
            log_callback("Creating Junction Symlink...")
            
        cmd = f'mklink /J "{src}" "{dest}"'
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        
        if result.returncode == 0:
            if log_callback:
                log_callback("Junction created successfully.")
            return True, "Program moved and linked successfully."
        else:
            if log_callback:
                log_callback(f"Failed to create junction: {result.stderr}")
            return False, f"Copied files but failed to create junction: {result.stderr}"
            
    except Exception as e:
        return False, f"An error occurred: {e}"
