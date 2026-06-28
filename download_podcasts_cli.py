#!/usr/bin/env python3
import argparse, datetime as dt, os, re, sys, time, xml.etree.ElementTree as ET
from urllib.parse import urlparse
import requests

UA_DEFAULT = "Mozilla/5.0 (Macintosh; Intel Mac OS X) AppleWebKit/537.36 Chrome/124 Safari/537.36"

def args_():
    p = argparse.ArgumentParser()
    p.add_argument("--feed", required=True)
    p.add_argument("--out", default="./downloads")
    p.add_argument("--limit", type=int)
    p.add_argument("--until", type=str, help="Only episodes on/before YYYY-MM-DD")
    p.add_argument("--since", type=str)
    p.add_argument("--timeout", type=int, default=15)
    p.add_argument("--user-agent", default=UA_DEFAULT)
    p.add_argument("--dry-run", action="store_true")
    return p.parse_args()

def safe_slug(s, max_len=120):
    s = re.sub(r"\s+", " ", s or "").strip()
    s = re.sub(r"[^\w\-\.\s\(\)\[\]&]+", "", s, flags=re.UNICODE).replace("/", "-")
    return (s[:max_len].rstrip() or "episode")

def d_rfc2822(text):
    try:
        from email.utils import parsedate_to_datetime
        return parsedate_to_datetime(text).date()
    except Exception:
        return None

def fetch(url, timeout, ua, max_retries=3):
    h = {"User-Agent": ua, "Accept": "application/rss+xml, text/xml;q=0.9, */*;q=0.8"}
    last = None
    for i in range(1, max_retries+1):
        try:
            r = requests.get(url, headers=h, timeout=timeout, allow_redirects=True)
            r.raise_for_status()
            return r.text
        except Exception as e:
            last = e
            time.sleep(min(1.5*i, 5))
    raise last

def items_from_rss(xml_text):
    root = ET.fromstring(xml_text)
    items = root.findall(".//item")
    out = []
    for it in items:
        title = (it.findtext("title") or "").strip()
        pub = d_rfc2822((it.findtext("pubDate") or "").strip())
        url = None
        enc = it.find("enclosure")
        if enc is not None:
            url = enc.get("url")
        if not url:
            for tag in it.findall(".//*"):
                if tag.tag.endswith("content") and tag.get("url", "").lower().endswith(".mp3"):
                    url = tag.get("url"); break
        out.append({"title": title, "pub": pub, "url": url})
    return out

def choose_name(base, title, pub, url):
    name_from_url = os.path.basename(urlparse(url).path) or "audio.mp3"
    ext = os.path.splitext(name_from_url)[1] or ".mp3"
    parts = [pub.isoformat() if pub else None, safe_slug(title) if title else None]
    name = " - ".join([p for p in parts if p]) + ext
    return os.path.join(base, name)

def head_size(url, timeout, ua):
    try:
        r = requests.head(url, timeout=timeout, allow_redirects=True, headers={"User-Agent": ua})
        if r.status_code >= 400: return None
        return int(r.headers.get("Content-Length") or 0)
    except Exception:
        return None

def download(url, dest, timeout, ua):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.exists(dest):
        return f"SKIP (exists): {os.path.basename(dest)}"
    size_hint = head_size(url, timeout, ua)
    with requests.get(url, stream=True, timeout=timeout, headers={"User-Agent": ua}) as r:
        r.raise_for_status()
        tmp = dest + ".part"
        with open(tmp, "wb") as f:
            got = 0
            for chunk in r.iter_content(chunk_size=131072):
                if chunk: f.write(chunk); got += len(chunk)
                # light progress line (not too spammy)
            os.replace(tmp, dest)
    if size_hint and got and abs(got - size_hint) > 1024:
        return f"OK (size {got/1_000_000:.1f} MB, expected {size_hint/1_000_000:.1f}): {os.path.basename(dest)}"
    return f"OK: {os.path.basename(dest)}"

def main():
    a = args_()
    print(f"Fetching feed (timeout {a.timeout}s): {a.feed}")
    xml = fetch(a.feed, a.timeout, a.user_agent)
    items = [i for i in items_from_rss(xml) if i["url"]]
    # newest first
    items.sort(key=lambda x: x["pub"] or dt.date(1970,1,1), reverse=True)
    if a.since:
        since = dt.date.fromisoformat(a.since)
        items = [i for i in items if i["pub"] and i["pub"] >= since]
    if a.until:
        until = dt.date.fromisoformat(a.until)
        items = [i for i in items if i["pub"] and i["pub"] <= until]
    if a.limit:
        items = items[:a.limit]
    if not items:
        print("No episodes found that match your filters."); return
    print(f"Found {len(items)} episode(s). Downloading to: {a.out}")
    for it in items:
        dest = choose_name(a.out, it["title"], it["pub"], it["url"])
        if a.dry_run:
            print(f"DRY-RUN: {os.path.basename(dest)} <- {it['url']}")
        else:
            try:
                print(download(it["url"], dest, a.timeout, a.user_agent))
            except Exception as e:
                print(f"SKIP (error): {os.path.basename(dest)} — {e}")
    print("Done.")
if __name__ == "__main__":
    main()
