#!/usr/bin/env python3
"""
Renumber podcast files based on episode numbers in titles
Handles the "I Love You, Now Go to Sleep" podcast format
"""

import os
import re
from pathlib import Path

# Directory containing your podcasts
PODCAST_DIR = Path("./i_love_you_go_to_sleep")

def extract_episode_number(filename):
    """Extract episode number from filename"""
    # Pattern 1: "XXX_YY. Title.mp3" where YY is the episode number
    match = re.search(r'\d+_(\d+)\.\s+', filename)
    if match:
        return int(match.group(1))
    
    # Pattern 2: Just a number followed by a period at the start (after prefix)
    match = re.search(r'^\d+_(\d+)\.', filename)
    if match:
        return int(match.group(1))
    
    return None

def get_files_to_rename(directory):
    """Get all files that need renaming"""
    files_info = []
    
    if not directory.exists():
        print(f"Error: Directory not found: {directory}")
        print(f"Looking for: {directory.absolute()}")
        return files_info
    
    # Find all mp3 files
    for filepath in directory.glob("*.mp3"):
        episode_num = extract_episode_number(filepath.name)
        
        if episode_num:
            # Extract the title part (everything after the "XXX_YY. " part)
            title_match = re.search(r'\d+_(?:\d+\.\s+)?(.*)', filepath.name)
            if title_match:
                title = title_match.group(1)
            else:
                title = filepath.name
            
            # Create new filename
            new_name = f"{episode_num:03d}_{title}"
            new_path = filepath.parent / new_name
            
            if filepath.name != new_name:
                files_info.append({
                    'old_path': filepath,
                    'new_path': new_path,
                    'episode': episode_num,
                    'old_name': filepath.name,
                    'new_name': new_name
                })
        else:
            # No episode number found - these are probably trailers or special episodes
            # We'll keep them at the end with their current numbering
            print(f"⚠️  No episode number found in: {filepath.name}")
    
    # Sort by episode number
    files_info.sort(key=lambda x: x['episode'])
    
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
        print(f"Episode {info['episode']:2d}:")
        print(f"  OLD: {info['old_name']}")
        print(f"  NEW: {info['new_name']}")
        print()
    
    return True

def rename_files(files_info):
    """Actually rename the files"""
    success_count = 0
    error_count = 0
    
    for info in files_info:
        try:
            info['old_path'].rename(info['new_path'])
            print(f"✓ Renamed episode {info['episode']}")
            success_count += 1
        except Exception as e:
            print(f"✗ Error renaming episode {info['episode']}: {e}")
            error_count += 1
    
    return success_count, error_count

def main():
    print("=" * 80)
    print("Podcast Episode Renumbering Tool")
    print("For: I Love You, Now Go to Sleep")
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
        print(f"\nFiles are now in correct episode order (001-039)")
    else:
        print("\nCancelled. No files were changed.")

if __name__ == "__main__":
    main()
