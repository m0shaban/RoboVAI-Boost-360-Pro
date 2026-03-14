"""
Startup Manager - RoboVAI
Manage Windows startup programs via the Registry.
"""
import winreg

STARTUP_LOCATIONS = [
    (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", "HKCU (المستخدم الحالي)"),
    (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run", "HKLM (كل المستخدمين)"),
]

def get_startup_items(log_callback=None):
    """Get all startup programs from registry."""
    items = []
    
    for hkey, path, location_name in STARTUP_LOCATIONS:
        try:
            with winreg.OpenKey(hkey, path, 0, winreg.KEY_READ) as key:
                i = 0
                while True:
                    try:
                        name, value, _ = winreg.EnumValue(key, i)
                        items.append({
                            'name': name,
                            'command': value,
                            'hkey': hkey,
                            'path': path,
                            'location': location_name,
                            'enabled': True
                        })
                        i += 1
                    except OSError:
                        break
        except Exception as e:
            if log_callback:
                log_callback(f"Cannot read {location_name}: {e}")
    
    return items

def disable_startup_item(item, log_callback=None):
    """Remove a startup entry from the registry (disable it)."""
    try:
        with winreg.OpenKey(item['hkey'], item['path'], 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, item['name'])
        if log_callback:
            log_callback(f"Disabled startup: {item['name']}")
        return True, f"تم تعطيل {item['name']} من بدء التشغيل."
    except PermissionError:
        return False, f"صلاحيات غير كافية لتعطيل {item['name']}. شغّل البرنامج كمسؤول."
    except Exception as e:
        return False, f"خطأ: {e}"

def enable_startup_item(name, command, hkey=winreg.HKEY_CURRENT_USER, log_callback=None):
    """Add a program back to startup."""
    path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        with winreg.OpenKey(hkey, path, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, name, 0, winreg.REG_SZ, command)
        if log_callback:
            log_callback(f"Enabled startup: {name}")
        return True, f"تم إضافة {name} لبدء التشغيل."
    except Exception as e:
        return False, f"خطأ: {e}"
