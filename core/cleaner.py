import os
import shutil
from core.utils import get_dir_size

def get_temp_paths(include_win_temp=True, include_user_temp=True, include_prefetch=True):
    paths = []
    if include_win_temp:
        paths.append(r"C:\Windows\Temp")
    if include_user_temp:
        user_temp = os.environ.get('TEMP')
        if user_temp:
            paths.append(user_temp)
    if include_prefetch:
        paths.append(r"C:\Windows\Prefetch")
    return paths

def scan_junk_files(paths):
    """Scan temp directories and return total size of junk files."""
    total_size = 0
    for path in paths:
        if path and os.path.exists(path):
            try:
                # Use custom get_dir_size to safely calculate size
                size = get_dir_size(path)
                total_size += size
            except Exception:
                pass
    return total_size

def clean_junk_files(paths, log_callback=None, progress_callback=None):
    """Clean the specified temp directories and return freed space."""
    total_freed = 0
    
    total_dirs = len(paths)
    for i, path in enumerate(paths):
        if not path or not os.path.exists(path):
            continue
            
        if log_callback:
            log_callback(f"Cleaning: {path}")
            
        try:
            freed_in_dir = 0
            for item in os.listdir(path):
                item_path = os.path.join(path, item)
                try:
                    size = os.path.getsize(item_path) if os.path.isfile(item_path) else get_dir_size(item_path)
                    
                    if os.path.isfile(item_path):
                        os.remove(item_path)
                    elif os.path.isdir(item_path):
                        shutil.rmtree(item_path)
                        
                    freed_in_dir += size
                except Exception:
                    pass # Skip files in use
                    
            total_freed += freed_in_dir
            if log_callback:
                log_callback(f"Freed {(freed_in_dir / (1024*1024)):.2f} MB in {path}")
                
        except Exception as e:
            if log_callback:
                log_callback(f"Error accessing {path}: {e}")
                
        if progress_callback:
            progress_callback(i + 1, total_dirs)

    return total_freed
