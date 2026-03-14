import os
import shutil
from core.utils import FILE_TYPES, get_dir_size

def get_drive_info(path):
    """Return total, used, and free space of a drive in bytes using shutil."""
    try:
        total, used, free = shutil.disk_usage(path)
        return {"total": total, "used": used, "free": free}
    except Exception as e:
        return None

def analyze_path(path, log_callback=None, progress_callback=None):
    """
    Perform a deep scan of the directory to find largest folders, largest files, 
    and total size per file type category.
    """
    dir_sizes = []
    file_sizes = []
    type_sizes = {k: 0 for k in FILE_TYPES.keys()}
    type_sizes['Others'] = 0

    try:
        if log_callback:
            log_callback("Scanning top-level directories...")
            
        with os.scandir(path) as it:
            top_level_entries = list(it)
            total_entries = len(top_level_entries)
            
            for i, entry in enumerate(top_level_entries):
                if entry.is_dir(follow_symlinks=False):
                    try:
                        size = get_dir_size(entry.path)
                        dir_sizes.append((entry.path, size))
                    except PermissionError:
                        pass
                
                if progress_callback:
                    # Update progress for Phase 1 (0-30%)
                     progress_callback(i + 1, total_entries, phase="folders")

        if log_callback:
            log_callback("Deep scanning for files and calculating sizes...")
            
        for root_dir, _, files in os.walk(path):
            for f in files:
                fp = os.path.join(root_dir, f)
                if not os.path.islink(fp):
                    try:
                        size = os.path.getsize(fp)
                        file_sizes.append((fp, size))
                        
                        # Categorize
                        ext = os.path.splitext(f)[1].lower()
                        categorized = False
                        for cat, exts in FILE_TYPES.items():
                            if ext in exts:
                                type_sizes[cat] += size
                                categorized = True
                                break
                        if not categorized:
                            type_sizes['Others'] += size
                    except:
                        pass

        dir_sizes.sort(key=lambda x: x[1], reverse=True)
        file_sizes.sort(key=lambda x: x[1], reverse=True)
        sorted_types = sorted(type_sizes.items(), key=lambda x: x[1], reverse=True)
        
        return {
            "top_dirs": dir_sizes[:100],
            "top_files": file_sizes[:100],
            "type_distribution": sorted_types
        }
        
    except Exception as e:
        if log_callback:
            log_callback(f"Error during analysis: {e}")
        return None
