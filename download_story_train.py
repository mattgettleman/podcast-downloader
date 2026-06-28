#!/usr/bin/env python3
"""
Story Train (GoKidGo) Podcast Downloader
Discovers the RSS feed and downloads all episodes.

Requirements:
    pip install feedparser requests beautifulsoup4

Usage:
    python3 download_story_train.py
    python3 download_story_train.py <RSS_URL>   # if you know the feed URL
"""

import feedparser
import requests
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlparse
import time

try:
    from bs4 import BeautifulSoup
    HAS_BS4 = True
except ImportError:
    HAS_BS4 = False

# Download directory
DOWNLOAD_DIR = Path("./story_train")

# Candidate RSS feed URLs to try (in order)
RSS_CANDIDATES = [
    # GoKidGo website RSS links
    "https://www.gokidgo.com/storytrain?format=rss",
    "https://www.gokidgo.com/storytrain/rss.xml",
    "https://www.gokidgo.com/podcast/feed",
    # Spreaker (previously confirmed hosting)
    "https://www.spreaker.com/show/story-train/episodes/feed",
    # Supercast (premium/free feed)
    "https://feeds.supercast.com/gokidgopod",
    # Common Spreaker API format
    "https://api.spreaker.com/show/story-train/episodes?format=xml",
]


def sanitize_filename(filename):
    """Remove invalid characters from filename"""
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    return filename.strip()


def find_rss_from_page(url):
    """Scrape a webpage to find RSS/podcast feed links"""
    if not HAS_BS4:
        print("  (Skipping page scrape — beautifulsoup4 not installed)")
        return None
    print(f"  Checking page for RSS links: {url}")
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')

        # Look for RSS/Atom link tags
        for tag in soup.find_all('link', type=['application/rss+xml', 'application/atom+xml']):
            href = tag.get('href')
            if href:
                print(f"  Found feed link tag: {href}")
                return href

        # Look for anchor tags pointing to RSS feeds
        for tag in soup.find_all('a', href=True):
            href = tag['href']
            if any(kw in href.lower() for kw in ['rss', 'feed', 'podcast', 'spreaker', 'podbean', 'simplecast', 'megaphone']):
                print(f"  Found anchor: {href}")

        # Look for spreaker embed or data attributes
        spreaker_match = re.search(r'spreaker\.com/show/([a-z0-9_-]+)', response.text)
        if spreaker_match:
            slug = spreaker_match.group(1)
            feed_url = f"https://www.spreaker.com/show/{slug}/episodes/feed"
            print(f"  Found Spreaker slug in page: {slug} → {feed_url}")
            return feed_url

        # Look for any RSS URL in page source
        rss_match = re.search(r'https?://[^\s"\'<>]+(?:rss|feed)[^\s"\'<>]*\.xml', response.text)
        if rss_match:
            print(f"  Found RSS URL in source: {rss_match.group(0)}")
            return rss_match.group(0)

    except Exception as e:
        print(f"  Could not fetch page: {e}")
    return None


def try_feed(url):
    """Attempt to parse a feed URL. Returns feed object if valid, None otherwise."""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, timeout=15)
        if response.status_code != 200:
            return None
        feed = feedparser.parse(response.text)
        if feed.entries:
            return feed
    except Exception:
        pass
    return None


def download_file(url, filepath):
    """Download a file with progress indication"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        }
        response = requests.get(url, stream=True, timeout=60, headers=headers)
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
                        print(f"\r  Progress: {progress:.1f}% ({downloaded//1024//1024}MB/{total_size//1024//1024}MB)", end='', flush=True)
        print()
        return True
    except Exception as e:
        print(f"\n  Error downloading: {e}")
        return False


def main():
    DOWNLOAD_DIR.mkdir(exist_ok=True)

    print("=" * 60)
    print("Story Train (GoKidGo) Downloader")
    print("=" * 60)

    # Step 1: Find the RSS feed
    feed = None
    feed_url_used = None

    # First, try scraping the GoKidGo page to find the feed link
    print("\nStep 1: Searching for RSS feed...")
    discovered = find_rss_from_page("https://www.gokidgo.com/storytrain")
    if discovered:
        feed = try_feed(discovered)
        if feed:
            feed_url_used = discovered
            print(f"  ✓ Found valid feed via page scrape: {discovered}")

    # Try each candidate URL
    if not feed:
        for url in RSS_CANDIDATES:
            print(f"  Trying: {url}")
            feed = try_feed(url)
            if feed:
                feed_url_used = url
                print(f"  ✓ Valid feed found!")
                break
            else:
                print(f"    ✗ No episodes")

    if not feed:
        print("\n✗ Could not find the RSS feed automatically.")
        print("\nTo find it manually:")
        print("  1. Go to https://www.gokidgo.com/storytrain in your browser")
        print("  2. Right-click → View Page Source")
        print("  3. Search (Cmd+F) for 'rss' or 'feed'")
        print("  4. Copy the feed URL and re-run this script with it:")
        print("     python3 download_story_train.py <RSS_URL>")
        sys.exit(1)

    # Step 2: Download all episodes
    print(f"\nStep 2: Downloading episodes from: {feed_url_used}")
    print(f"Feed title: {feed.feed.get('title', 'Story Train')}")
    print(f"Episodes found: {len(feed.entries)}\n")

    total = len(feed.entries)
    downloaded = 0
    skipped = 0

    for idx, entry in enumerate(feed.entries, 1):
        title = entry.get('title', f'Episode_{idx}')
        print(f"[{idx}/{total}] {title}")

        # Find audio URL
        audio_url = None
        for link in entry.get('links', []):
            if 'audio' in link.get('type', ''):
                audio_url = link.get('href')
                break
        if not audio_url and hasattr(entry, 'enclosures') and entry.enclosures:
            audio_url = entry.enclosures[0].get('href')

        if not audio_url:
            print("  No audio URL found, skipping.")
            skipped += 1
            continue

        ext = os.path.splitext(urlparse(audio_url).path)[1] or '.mp3'
        filename = sanitize_filename(f"{idx:03d}_{title}{ext}")
        filepath = DOWNLOAD_DIR / filename

        if filepath.exists():
            print(f"  Already exists, skipping.")
            skipped += 1
            continue

        print(f"  Downloading...")
        if download_file(audio_url, filepath):
            downloaded += 1
            print(f"  ✓ Saved: {filepath.name}")
        else:
            skipped += 1

        time.sleep(0.5)

    print(f"\n{'='*60}")
    print("COMPLETE")
    print(f"{'='*60}")
    print(f"Episodes found:       {total}")
    print(f"Downloaded:           {downloaded}")
    print(f"Skipped/errors:       {skipped}")
    print(f"Saved to:             {DOWNLOAD_DIR.absolute()}")


if __name__ == "__main__":
    # Allow passing a known RSS URL as argument
    if len(sys.argv) > 1:
        manual_url = sys.argv[1]
        print(f"Using provided RSS URL: {manual_url}")
        DOWNLOAD_DIR.mkdir(exist_ok=True)
        feed = try_feed(manual_url)
        if not feed:
            print(f"Error: Could not parse feed at {manual_url}")
            sys.exit(1)
        # Patch so main() uses this feed
        RSS_CANDIDATES.insert(0, manual_url)
    main()
