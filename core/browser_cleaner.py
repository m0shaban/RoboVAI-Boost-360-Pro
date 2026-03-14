"""
Browser Cache Cleaner - RoboVAI
Clean cache, cookies, and history for Chrome, Edge, and Firefox.
"""
import os
import shutil
from pathlib import Path

BROWSER_PROFILES = {
    'Google Chrome': {
        'base': Path(os.environ.get('LOCALAPPDATA', '')) / 'Google' / 'Chrome' / 'User Data',
        'cache_dirs': ['Default/Cache', 'Default/Code Cache', 'Default/GPUCache', 'ShaderCache'],
        'cookie_files': ['Default/Cookies', 'Default/Cookies-journal'],
        'history_files': ['Default/History', 'Default/History-journal'],
    },
    'Microsoft Edge': {
        'base': Path(os.environ.get('LOCALAPPDATA', '')) / 'Microsoft' / 'Edge' / 'User Data',
        'cache_dirs': ['Default/Cache', 'Default/Code Cache', 'Default/GPUCache', 'ShaderCache'],
        'cookie_files': ['Default/Cookies', 'Default/Cookies-journal'],
        'history_files': ['Default/History', 'Default/History-journal'],
    },
    'Mozilla Firefox': {
        'base': Path(os.environ.get('APPDATA', '')) / 'Mozilla' / 'Firefox' / 'Profiles',
        'cache_dirs': [],  # Firefox cache is elsewhere
        'cookie_files': [],
        'history_files': [],
        'is_firefox': True
    }
}

FIREFOX_CACHE = Path(os.environ.get('LOCALAPPDATA', '')) / 'Mozilla' / 'Firefox' / 'Profiles'

def scan_browser_cache(log_callback=None):
    """Scan all browsers and return total cache size and details."""
    results = {}
    
    for browser_name, profile in BROWSER_PROFILES.items():
        base = profile['base']
        browser_total = 0
        browser_details = []
        
        if not base.exists():
            continue
        
        if profile.get('is_firefox'):
            # Firefox: scan all profile dirs
            try:
                for profile_dir in base.iterdir():
                    if profile_dir.is_dir():
                        cache2 = profile_dir / 'cache2'
                        if cache2.exists():
                            size = _get_dir_size_safe(cache2)
                            browser_total += size
                            browser_details.append(('cache2', size))
                        
                        for fname in ['cookies.sqlite', 'places.sqlite']:
                            fp = profile_dir / fname
                            if fp.exists():
                                size = fp.stat().st_size
                                browser_total += size
                                browser_details.append((fname, size))
            except:
                pass
        else:
            # Chromium-based
            for cache_dir in profile.get('cache_dirs', []):
                full_path = base / cache_dir
                if full_path.exists():
                    size = _get_dir_size_safe(full_path)
                    browser_total += size
                    browser_details.append((cache_dir, size))
            
            for cookie_file in profile.get('cookie_files', []):
                fp = base / cookie_file
                if fp.exists():
                    try:
                        size = fp.stat().st_size
                        browser_total += size
                        browser_details.append((cookie_file, size))
                    except:
                        pass
        
        if browser_total > 0:
            results[browser_name] = {
                'total_size': browser_total,
                'details': browser_details
            }
            if log_callback:
                log_callback(f"Found {browser_name}: {browser_total / (1024*1024):.1f} MB cache")
    
    return results

def clean_browser_cache(browsers_to_clean, clean_cache=True, clean_cookies=False, log_callback=None):
    """Clean specified browser caches."""
    total_freed = 0
    
    for browser_name in browsers_to_clean:
        profile = BROWSER_PROFILES.get(browser_name)
        if not profile:
            continue
            
        base = profile['base']
        if not base.exists():
            continue
        
        if log_callback:
            log_callback(f"Cleaning {browser_name}...")
        
        if profile.get('is_firefox'):
            # Firefox
            try:
                for profile_dir in base.iterdir():
                    if profile_dir.is_dir():
                        if clean_cache:
                            cache2 = profile_dir / 'cache2'
                            if cache2.exists():
                                freed = _delete_dir_contents(cache2)
                                total_freed += freed
                        if clean_cookies:
                            for fname in ['cookies.sqlite']:
                                fp = profile_dir / fname
                                if fp.exists():
                                    try:
                                        size = fp.stat().st_size
                                        os.remove(str(fp))
                                        total_freed += size
                                    except:
                                        pass
            except:
                pass
        else:
            # Chromium-based
            if clean_cache:
                for cache_dir in profile.get('cache_dirs', []):
                    full_path = base / cache_dir
                    if full_path.exists():
                        freed = _delete_dir_contents(full_path)
                        total_freed += freed
            
            if clean_cookies:
                for cookie_file in profile.get('cookie_files', []):
                    fp = base / cookie_file
                    if fp.exists():
                        try:
                            size = fp.stat().st_size
                            os.remove(str(fp))
                            total_freed += size
                        except:
                            pass
        
        if log_callback:
            log_callback(f"Finished cleaning {browser_name}.")
    
    return total_freed

def _get_dir_size_safe(path):
    total = 0
    try:
        for entry in os.scandir(str(path)):
            if entry.is_file(follow_symlinks=False):
                total += entry.stat().st_size
            elif entry.is_dir(follow_symlinks=False):
                total += _get_dir_size_safe(entry.path)
    except:
        pass
    return total

def _delete_dir_contents(dir_path):
    freed = 0
    try:
        for item in os.listdir(str(dir_path)):
            item_path = os.path.join(str(dir_path), item)
            try:
                if os.path.isfile(item_path):
                    size = os.path.getsize(item_path)
                    os.remove(item_path)
                    freed += size
                elif os.path.isdir(item_path):
                    size = _get_dir_size_safe(item_path)
                    shutil.rmtree(item_path)
                    freed += size
            except:
                pass
    except:
        pass
    return freed
