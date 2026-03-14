import sys
import os

# Add the parent directory to the path so we can import 'core'
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.organizer import scan_folder, organize_files

def test():
    test_dir = r"e:\apps\organizer\test_dir"
    print(f"Scanning directory: {test_dir}")
    
    files_to_move = scan_folder(test_dir)
    print(f"Found {len(files_to_move)} files to move:")
    for f in files_to_move:
        print(f"  - {f['name']} -> {f['category']}")
        
    if files_to_move:
        print("\nOrganizing files...")
        moved = organize_files(files_to_move, test_dir, log_callback=print)
        print(f"Successfully moved {moved} files.")
        
    print("\nVerifying directory structure...")
    for root, dirs, files in os.walk(test_dir):
        print(f"[{os.path.basename(root)}]")
        for d in dirs:
            print(f"  + {d}/")
        for f in files:
            print(f"  - {f}")

if __name__ == "__main__":
    test()
