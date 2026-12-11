#!/usr/bin/env python3
"""
Free Stock Video Fetcher (No API Key Required)
Uses Pixabay + Coverr public endpoints for daily B-roll
"""
import json
import os
import requests
import sys
from pathlib import Path
from urllib.parse import quote

# Config
DOWNLOAD_DIR = Path("/home/marvel/bro-content/content_pipeline/downloads")
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Search queries for BRO-relevant B-roll
SEARCH_QUERIES = [
    "programming laptop code",
    "mobile app phone",
    "kenya city street",
    "africa technology",
    "coding terminal",
    "server room",
    "team meeting",
    "react flutter code",
    "database dashboard",
    "git terminal",
]

def search_pixabay(query: str, per_page: int = 5) -> list:
    """Search Pixabay for videos (public API, no key needed for basic use)."""
    try:
        url = "https://pixabay.com/videos/"
        params = {
            "q": query,
            "per_page": per_page,
            "orientation": "vertical",
        }
        
        headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        
        resp = requests.get(url, params=params, headers=headers, timeout=20)
        
        if resp.status_code == 200:
            # Parse video URLs from HTML (Pixabay doesn't have clean JSON API without key)
            # Extract video download links
            import re
            video_pattern = r'https://cdn\.pixabay\.com/video/[^"]+\.mp4'
            videos = re.findall(video_pattern, resp.text)
            
            # Also look for titles
            title_pattern = r'<h2[^>]*>([^<]+)</h2>'
            titles = re.findall(title_pattern, resp.text)
            
            results = []
            for i, (vid_url) in enumerate(videos[:per_page]):
                results.append({
                    "id": i+1,
                    "url": vid_url,
                    "title": titles[i] if i < len(titles) else f"pixabay_{i+1}",
                    "source": "pixabay",
                    "query": query,
                })
            
            return results
        else:
            print(f"⚠️  Pixabay search failed: {resp.status_code}")
            return []
    
    except Exception as e:
        print(f"⚠️  Pixabay error: {e}")
        return []

def download_video(url: str, dest: Path, source: str = "stock") -> bool:
    """Download video file."""
    try:
        resp = requests.get(url, stream=True, timeout=120, allow_redirects=True)
        if resp.status_code == 200:
            dest.parent.mkdir(parents=True, exist_ok=True)
            with open(dest, "wb") as f:
                for chunk in resp.iter_content(chunk_size=65536):
                    f.write(chunk)
            
            size_mb = dest.stat().st_size / (1024 * 1024)
            if size_mb > 0.1:
                print(f"  ✅ {source}: {dest.name} ({size_mb:.1f} MB)")
                return True
            else:
                dest.unlink()
                print(f"  ⚠️  Too small, removed")
                return False
        else:
            print(f"  ❌ Download failed: {resp.status_code}")
    except Exception as e:
        print(f"  ❌ Download error: {e}")
    return False

def fetch_daily_footage(num_clips: int = 8) -> list:
    """Fetch and download daily B-roll clips."""
    downloaded = []
    
    # Rotate queries based on day for variety
    import datetime
    day_of_year = int(datetime.datetime.now().strftime("%j"))
    rotated = SEARCH_QUERIES[day_of_year % len(SEARCH_QUERIES):] + SEARCH_QUERIES[:day_of_year % len(SEARCH_QUERIES)]
    
    for query in rotated:
        if len(downloaded) >= num_clips:
            break
        
        print(f"🔍 Searching Pixabay: '{query}'")
        videos = search_pixabay(query, per_page=3)
        
        for video in videos:
            if len(downloaded) >= num_clips:
                break
            
            dest = DOWNLOAD_DIR / f"{video['source']}_{video['id']}_{query.replace(' ', '_')[:20]}.mp4"
            
            if dest.exists():
                print(f"  ⏭️  Already have: {dest.name}")
                downloaded.append(video)
                continue
            
            if download_video(video["url"], dest, source=video["source"]):
                video["path"] = str(dest)
                downloaded.append(video)
    
    return downloaded

def main():
    num_clips = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    
    print(f"🎬 Fetching {num_clips} free stock clips...")
    clips = fetch_daily_footage(num_clips)
    
    # Save manifest
    manifest = {
        "date": __import__("datetime").datetime.now().strftime("%Y-%m-%d"),
        "clips": clips,
        "count": len(clips),
    }
    
    manifest_path = "/home/marvel/bro-content/content_pipeline/pexels/pexels_manifest.json"
    os.makedirs(os.path.dirname(manifest_path), exist_ok=True)
    
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
    
    print(f"\n✅ Fetched {len(clips)} clips")
    print(f"📄 Manifest saved to {manifest_path}")
    
    for clip in clips:
        print(f"  - {clip.get('path', clip.get('url', 'N/A'))}")

if __name__ == "__main__":
    main()
