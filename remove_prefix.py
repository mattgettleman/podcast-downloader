#!/usr/bin/env python3
"""
Remove first 4 characters from podcast filenames
Removes the "XXX_" prefix from all files
"""

import os
from pathlib import Path

# Directory containing your podcasts
PODCAST_DIR = Path("/Users/mattgettleman/podcast_downloader/i_love_you_go_to_sleep")

def get_files_to_rename(directory):
    """Get all files that need renaming"""
    files_info = []
    
    if not directory.exists():
        print(f"Error: Directory not found: {directory}")
        print(f"Looking for: {directory.absolute()}")
        return files_info
    
    # Find all mp3 files
    for filepath in directory.glob("*.mp3"):
        old_name = filepath.name
        
        # Remove first 4 characters
        if len(old_name) > 4:
            new_name = old_name[4:]
            new_path = filepath.parent / new_name
            
            files_info.append({
                'old_path': filepath,
                'new_path': new_path,
                'old_name': old_name,
                'new_name': new_name
            })
    
    # Sort alphabetically by old name for consistent display
    files_info.sort(key=lambda x: x['old_name'])
    
    return files_info

def preview_changes(files_info):
    """Show what will be changed"""
    if not files_info:
        print("No files need renaming!")
        return False
    
    print(f"\n{'='*80}")
    print(f"Found {len(files_info)} files to rename")
    print(f"{'='*80}\n")
    
    for info in files_info:
        print(f"OLD: {info['old_name']}")
        print(f"NEW: {info['new_name']}")
        print()
    
    return True

def rename_files(files_info):
    """Actually rename the files"""
    success_count = 0
    error_count = 0
    
    for info in files_info:
        try:
            info['old_path'].rename(info['new_path'])
            print(f"✓ {info['new_name']}")
            success_count += 1
        except Exception as e:
            print(f"✗ Error renaming {info['old_name']}: {e}")
            error_count += 1
    
    return success_count, error_count

def main():
    print("=" * 80)
    print("Remove First 4 Characters from Filenames")
    print("=" * 80)
    
    # Get files to rename
    files_info = get_files_to_rename(PODCAST_DIR)
    
    # Preview changes
    if not preview_changes(files_info):
        return
    
    # Ask for confirmation
    print("=" * 80)
    response = input("\nProceed with renaming? (yes/no): ").strip().lower()
    
    if response in ['yes', 'y']:
        print("\n" + "=" * 80)
        print("Renaming files...")
        print("=" * 80 + "\n")
        
        success, errors = rename_files(files_info)
        
        print("\n" + "=" * 80)
        print("COMPLETE!")
        print("=" * 80)
        print(f"✓ Successfully renamed: {success} files")
        if errors > 0:
            print(f"✗ Errors: {errors} files")
    else:
        print("\nCancelled. No files were changed.")

if __name__ == "__main__":
    main()
