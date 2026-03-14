import shutil
from datetime import datetime
from pathlib import Path

from core.paths import get_runtime_file
from core.undo import append_to_history
from core.utils import FILE_TYPES, is_safe_to_touch

HISTORY_FILE = get_runtime_file("history.json")

def scan_folder(target_dir):
    """Scan and return a list of files that can be organized."""
    target_path = Path(target_dir)
    if not target_path.exists() or not is_safe_to_touch(target_dir):
        return []

    files_to_move = []
    try:
        for item in target_path.iterdir():
            if item.is_file():
                if item.name in ['main.py', 'org.py', 'history.json', 'config.json']:
                    continue

                file_ext = item.suffix.lower()
                destination_folder = None

                for category, extensions in FILE_TYPES.items():
                    if file_ext in extensions:
                        destination_folder = category
                        break

                if destination_folder:
                    files_to_move.append({
                        'path': str(item),
                        'name': item.name,
                        'category': destination_folder,
                        'ext': file_ext
                    })
    except Exception as e:
        print(f"Error scanning {target_dir}: {e}")
    
    return files_to_move

def organize_files(files_to_move, target_dir, backup=False, progress_callback=None, log_callback=None):
    """Move files to their respective category folders."""
    target_path = Path(target_dir)
    total_files = len(files_to_move)
    moved_files = 0
    
    # Setup Backup folder
    backup_path = target_path / "RoboVAI_Backup"
    if backup:
        backup_path.mkdir(exist_ok=True)
        if log_callback:
            log_callback(f"Backup mode enabled. Backing up to: {backup_path}")
            
    history_entry = {
        "timestamp": datetime.now().isoformat(),
        "folder": str(target_dir),
        "actions": []
    }

    for i, file_info in enumerate(files_to_move):
        item_path = Path(file_info['path'])
        dest_folder = target_path / file_info['category']
        dest_folder.mkdir(exist_ok=True)
        
        new_path = dest_folder / file_info['name']
        
        # Handle duplicate names
        if new_path.exists():
            base = new_path.stem
            ext = new_path.suffix
            counter = 1
            while new_path.exists():
                new_path = dest_folder / f"{base}_{counter}{ext}"
                counter += 1
        
        try:
            # Backup first if enabled
            if backup:
                try:
                    shutil.copy2(str(item_path), str(backup_path / item_path.name))
                except Exception as e:
                    if log_callback: log_callback(f"Failed to backup {item_path.name}: {e}")
            
            shutil.move(str(item_path), str(new_path))
            moved_files += 1
            
            history_entry["actions"].append({
                "original": str(item_path),
                "new": str(new_path)
            })

            if log_callback:
                log_callback(f"Moved: {file_info['name']} -> {file_info['category']}")
            if progress_callback:
                progress_callback(i + 1, total_files)
                
        except Exception as e:
            if log_callback:
                log_callback(f"Failed to move {file_info['name']}: {e}")

    # Save history
    if moved_files > 0:
        append_to_history(history_entry)

    return moved_files
