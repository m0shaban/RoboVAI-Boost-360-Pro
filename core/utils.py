import ctypes
import os
import string
from pathlib import Path

FILE_TYPES = {
    'Images': ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg', '.webp', '.ico'],
    'Videos': ['.mp4', '.mkv', '.avi', '.mov', '.wmv', '.flv', '.webm'],
    'Documents': ['.pdf', '.docx', '.doc', '.xlsx', '.xls', '.pptx', '.ppt', '.txt', '.csv', '.rtf'],
    'Archives': ['.zip', '.rar', '.7z', '.tar', '.gz', '.iso'],
    'Executables': ['.exe', '.msi', '.bat', '.cmd'],
    'Audio': ['.mp3', '.wav', '.aac', '.flac', '.ogg', '.m4a'],
    'Code': ['.py', '.js', '.html', '.css', '.cpp', '.c', '.java', '.json', '.xml']
}

IGNORED_DIRS = {
    '.git', '.svn', '.vscode', '.idea', 'node_modules', 'venv', 'env', '__pycache__',
    'Windows', 'Program Files', 'Program Files (x86)', 'AppData', 'ProgramData', 'System Volume Information', '$RECYCLE.BIN'
}

MARKER_FILES = {'package.json', 'requirements.txt', 'pom.xml', 'index.html', 'main.py', '.gitignore', 'docker-compose.yml'}


def is_admin():
    """التحقق مما إذا كان البرنامج يعمل بصلاحيات مسؤول"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def get_available_drives():
    """الحصول على قائمة بجميع الأقراص المتاحة في النظام"""
    drives = []
    bitmask = ctypes.windll.kernel32.GetLogicalDrives()
    for letter in string.ascii_uppercase:
        if bitmask & 1:
            drives.append(f"{letter}:\\")
        bitmask >>= 1
    return drives

def is_safe_to_touch(folder_path):
    """التحقق من أمان المجلد لتجنب العبث بملفات النظام والمشاريع"""
    path = Path(folder_path)
    for part in path.parts:
        if part in IGNORED_DIRS:
            return False
    try:
        files_in_dir = {f.name for f in path.iterdir() if f.is_file()}
        if not files_in_dir.isdisjoint(MARKER_FILES):
            return False
    except (PermissionError, OSError):
        return False
    return True

def get_dir_size(path):
    """حساب حجم المجلد بطريقة أسرع باستخدام os.scandir بدلاً من os.walk"""
    total = 0
    try:
        with os.scandir(path) as it:
            for entry in it:
                if entry.is_file(follow_symlinks=False):
                    total += entry.stat().st_size
                elif entry.is_dir(follow_symlinks=False):
                    total += get_dir_size(entry.path)
    except:
        pass
    return total

def format_size(d_size):
    """Format bytes into human-readable sizes."""
    if d_size >= 1024**3: return f"{d_size / (1024**3):.2f} GB"
    if d_size >= 1024**2: return f"{d_size / (1024**2):.2f} MB"
    if d_size >= 1024: return f"{d_size / 1024:.2f} KB"
    return f"{d_size} B"
