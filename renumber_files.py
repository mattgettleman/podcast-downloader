#!/usr/bin/env python3
"""
Renumber podcast files based on episode numbers in titles
"""

import os
import re
from pathlib import Path

# Directory containing your podcasts
PODCAST_DIR = Path("./i_love_you_go_to_sleep")

def extract_episode_number(filename):
    """Extract episode number from filename like 'Chapter 10' or 'Episode 10'"""
    # Look for patterns like "Chapter 10", "Episode 10", "Ep 10", "E10", etc.
    patterns = [
        r'Chapter[_\s]+(\d+)',
        r'Episode[_\s]+(\d+)',
        r'Ep[_\s]+(\d+)',
        r'E(\d+)',
        r'#(\d+)',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, filename, re.IGNORECASE)
        if match:
            return int(match.group(1))
    
    return None

def renumber_files(directory, dry_run=True):
    """Renumber files in directory based on episode numbers in titles"""
    
    if not directory.exists():
        print(f"Error: Directory not found: {directory}")
        return
    
    # Process each subdirectory
    for subdir in directory.iterdir():
        if not subdir.is_dir():
            continue
        
        print(f"\n{'='*60}")
        print(f"Processing: {subdir.name}")
        print(f"{'='*60}\n")
        
        files_to_rename = []
        
        # Find all audio files
        for filepath in subdir.iterdir():
            if filepath.is_file() and filepath.suffix in ['.mp3', '.m4a', '.wav', '.ogg']:
                episode_num = extract_episode_number(filepath.name)
                
                if episode_num:
                    # Remove old number prefix (XXX_)
                    old_name = filepath.name
                    name_without_prefix = re.sub(r'^\d+_', '', old_name)
                    
                    # Create new filename with correct episode number
                    new_name = f"{episode_num:03d}_{name_without_prefix}"
                    new_path = filepath.parent / new_name
                    
                    if old_name != new_name:
                        files_to_rename.append((filepath, new_path, episode_num))
        
        # Sort by episode number
        files_to_rename.sort(key=lambda x: x[2])
        
        if not files_to_rename:
            print("No files need renaming in this folder.")
            continue
        
        # Show what will be renamed
        for old_path, new_path, ep_num in files_to_rename:
            if dry_run:
                print(f"[Ep {ep_num:3d}] WOULD RENAME:")
            else:
                print(f"[Ep {ep_num:3d}] RENAMING:")
            print(f"  FROM: {old_path.name}")
            print(f"  TO:   {new_path.name}")
            
            if not dry_run:
                try:
                    old_path.rename(new_path)
                    print(f"  ✓ Done")
                except Exception as e:
                    print(f"  ✗ Error: {e}")
            print()

def main():
    print("Podcast File Renumbering Tool")
    print("="*60)
    
    # First do a dry run to show what would change
    print("\n*** DRY RUN - Showing what would be renamed ***\n")
    renumber_files(PODCAST_DIR, dry_run=True)
    
    print("\n" + "="*60)
    response = input("\nProceed with renaming? (yes/no): ").strip().lower()
    
    if response in ['yes', 'y']:
        print("\n*** RENAMING FILES ***\n")
        renumber_files(PODCAST_DIR, dry_run=False)
        print("\n✓ Renaming complete!")
    else:
        print("\nCancelled. No files were changed.")

if __name__ == "__main__":
    main()
