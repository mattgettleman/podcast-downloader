#!/usr/bin/env python3
"""
Patreon Podcast Downloader
Downloads all podcast episodes from RSS feeds
"""

import feedparser
import requests
import os
from pathlib import Path
from urllib.parse import urlparse
import time

# Your RSS feed URLs
RSS_FEEDS = [
    "https://feed.podbean.com/bedtimesleepstories/feed.xml"
]

# Download directory
DOWNLOAD_DIR = Path("./i_love_you_go_to_sleep")

def sanitize_filename(filename):
    """Remove invalid characters from filename"""
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    return filename

def download_file(url, filepath):
    """Download a file with progress indication"""
    try:
        response = requests.get(url, stream=True, timeout=30)
        response.raise_for_status()
        
        total_size = int(response.headers.get('content-length', 0))
        
        with open(filepath, 'wb') as f:
            if total_size == 0:
                f.write(response.content)
            else:
                downloaded = 0
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        progress = (downloaded / total_size) * 100
                        print(f"\r  Progress: {progress:.1f}%", end='', flush=True)
        print()  # New line after progress
        return True
    except Exception as e:
        print(f"\n  Error downloading: {e}")
        return False

def main():
    # Create download directory
    DOWNLOAD_DIR.mkdir(exist_ok=True)
    
    print(f"Downloading podcasts to: {DOWNLOAD_DIR.absolute()}\n")
    
    total_episodes = 0
    downloaded = 0
    skipped = 0
    
    for feed_idx, feed_url in enumerate(RSS_FEEDS, 1):
        print(f"\n{'='*60}")
        print(f"Processing Feed {feed_idx}/{len(RSS_FEEDS)}")
        print(f"{'='*60}")
        
        try:
            # Parse RSS feed
            print("Fetching feed...")
            feed = feedparser.parse(feed_url)
            
            if not feed.entries:
                print("No episodes found in this feed.")
                continue
            
            # Get feed title for subfolder
            feed_title = sanitize_filename(feed.feed.get('title', f'Feed_{feed_idx}'))
            feed_dir = DOWNLOAD_DIR / feed_title
            feed_dir.mkdir(exist_ok=True)
            
            print(f"Feed: {feed.feed.get('title', 'Unknown')}")
            print(f"Episodes found: {len(feed.entries)}\n")
            
            # Download each episode
            for idx, entry in enumerate(feed.entries, 1):
                total_episodes += 1
                title = entry.get('title', f'Episode_{idx}')
                print(f"[{idx}/{len(feed.entries)}] {title}")
                
                # Find audio enclosure
                audio_url = None
                for link in entry.get('links', []):
                    if 'audio' in link.get('type', ''):
                        audio_url = link.get('href')
                        break
                
                # Fallback to enclosures
                if not audio_url and hasattr(entry, 'enclosures') and entry.enclosures:
                    audio_url = entry.enclosures[0].get('href')
                
                if not audio_url:
                    print("  No audio URL found, skipping.")
                    skipped += 1
                    continue
                
                # Generate filename
                ext = os.path.splitext(urlparse(audio_url).path)[1] or '.mp3'
                filename = sanitize_filename(f"{idx:03d}_{title}{ext}")
                filepath = feed_dir / filename
                
                # Skip if already downloaded
                if filepath.exists():
                    print(f"  Already exists, skipping.")
                    skipped += 1
                    continue
                
                # Download
                print(f"  Downloading...")
                if download_file(audio_url, filepath):
                    downloaded += 1
                    print(f"  ✓ Saved to: {filepath.name}")
                else:
                    skipped += 1
                
                # Be nice to the server
                time.sleep(1)
        
        except Exception as e:
            print(f"Error processing feed: {e}")
            continue
    
    # Summary
    print(f"\n{'='*60}")
    print("DOWNLOAD COMPLETE")
    print(f"{'='*60}")
    print(f"Total episodes found: {total_episodes}")
    print(f"Successfully downloaded: {downloaded}")
    print(f"Skipped (already exists or errors): {skipped}")
    print(f"\nFiles saved to: {DOWNLOAD_DIR.absolute()}")

if __name__ == "__main__":
    main()
