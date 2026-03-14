import json
import shutil
from pathlib import Path

from core.paths import get_runtime_file

HISTORY_FILE = get_runtime_file("history.json")

def get_history():
    """Retrieve the operation history."""
    if HISTORY_FILE.exists():
        try:
            with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return []
    return []

def save_history(history):
    """Save the operation history."""
    try:
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            json.dump(history, f, indent=4)
    except Exception:
        return False
    return True

def append_to_history(history_entry):
    """Append a new entry to the history file."""
    history = get_history()
    history.append(history_entry)
    return save_history(history)

def undo_last_action(log_callback=None):
    """Undo the last organizing action."""
    history = get_history()
    
    if not history:
        return False, "لا توجد عمليات سابقة لاستعادتها."
        
    last_entry = history.pop() # Get the most recent
    actions = last_entry.get("actions", [])
    
    if not actions:
        save_history(history)
        return False, "العملية السابقة كانت فارغة."
        
    if log_callback:
        log_callback(f"Undoing operation from {last_entry.get('timestamp')} in {last_entry.get('folder')}")
        
    success_count = 0
    fail_count = 0
    
    for action in actions:
        orig = Path(action["original"])
        new_loc = Path(action["new"])
        
        if new_loc.exists():
            try:
                shutil.move(str(new_loc), str(orig))
                success_count += 1
                if log_callback:
                    log_callback(f"Restored: {new_loc.name} -> {orig.parent}")
            except Exception as e:
                fail_count += 1
                if log_callback:
                    log_callback(f"Failed to restore {new_loc.name}: {e}")
        else:
            fail_count += 1
            if log_callback:
                log_callback(f"File not found at {new_loc}, cannot restore.")
                
    # Save the updated history (without the last entry)
    save_history(history)
    
    msg = f"تم استعادة {success_count} ملف بنجاح."
    if fail_count > 0:
        msg += f" (فشل استعادة {fail_count} ملف)"
        
    return True, msg
