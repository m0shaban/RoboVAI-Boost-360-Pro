import os
import hashlib
from pathlib import Path
from core.utils import IGNORED_DIRS

def compute_file_hash(filepath, chunk_size=8192):
    """Compute SHA256 hash of a file."""
    h = hashlib.sha256()
    try:
        with open(filepath, 'rb') as f:
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return None

def find_duplicates(target_dir, log_callback=None, progress_callback=None):
    """
    Find duplicate files in the given directory.
    Strategy: Group files by size first, then hash only groups with identical sizes.
    Returns a dict: { hash: [list_of_file_paths, ...] } where len >= 2.
    """
    size_map = {}    # size -> [paths]
    duplicates = {}  # hash -> [paths]

    if log_callback:
        log_callback(f"Scanning files in {target_dir}...")

    # Phase 1: Group by size
    file_count = 0
    for root, dirs, files in os.walk(target_dir):
        # Skip ignored directories
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]
        for f in files:
            fp = os.path.join(root, f)
            try:
                size = os.path.getsize(fp)
                if size > 0:  # Skip empty files
                    size_map.setdefault(size, []).append(fp)
                    file_count += 1
            except OSError:
                pass

    if log_callback:
        log_callback(f"Found {file_count} files. Checking for size matches...")

    # Phase 2: For groups with same size, compute hash
    candidates = {s: paths for s, paths in size_map.items() if len(paths) >= 2}
    total_candidates = sum(len(paths) for paths in candidates.values())
    processed = 0

    for size, paths in candidates.items():
        hash_map = {}
        for fp in paths:
            file_hash = compute_file_hash(fp)
            if file_hash:
                hash_map.setdefault(file_hash, []).append(fp)
            processed += 1
            if progress_callback:
                progress_callback(processed, total_candidates)

        for h, fpaths in hash_map.items():
            if len(fpaths) >= 2:
                duplicates[h] = fpaths

    if log_callback:
        total_dup_files = sum(len(v) for v in duplicates.values())
        log_callback(f"Found {len(duplicates)} duplicate groups ({total_dup_files} files).")

    return duplicates

def delete_duplicates(duplicates, keep_first=True, log_callback=None):
    """Delete duplicate files, keeping the first occurrence in each group."""
    deleted_count = 0
    freed_space = 0

    for h, paths in duplicates.items():
        to_delete = paths[1:] if keep_first else paths
        for fp in to_delete:
            try:
                size = os.path.getsize(fp)
                os.remove(fp)
                deleted_count += 1
                freed_space += size
                if log_callback:
                    log_callback(f"Deleted: {fp}")
            except Exception as e:
                if log_callback:
                    log_callback(f"Failed to delete {fp}: {e}")

    return deleted_count, freed_space
