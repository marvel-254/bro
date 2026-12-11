#!/usr/bin/env python3
"""
Pexels Free Stock Video Fetcher
Downloads royalty-free B-roll for daily videos
No API key required for basic usage (rate limited)
"""
import json
import os
import random
import requests
import sys
from pathlib import Path

# Config
DOWNLOAD_DIR = Path("/home/marvel/bro-content/content_pipeline/downloads")
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Search queries for BRO-relevant B-roll
SEARCH_QUERIES = [
    "coding programming laptop",
    "software development terminal",
    "mobile app phone screen",
    "kenya africa city street",
    "kericho tea plantation",
    "team collaboration meeting",
    "server room datacenter",
    "react native flutter code",
    "supabase database dashboard",
    "git commit push terminal",
]

def search_pexels(query: str, per_page: int = 5) -> list:
    """Search Pexels for videos (no API key - public endpoint)."""
    try:
        url = "https://api.pexels.com/videos/search"
        params = {
            "query": query,
            "per_page": per_page,
            "orientation": "portrait",
        }
        # Pexels public API doesn't require key for basic search
        # But we'll use the API key if available
        headers = {}
        api_key = os.getenv("PEXELS_API_KEY")
        if api_key:
            headers["Authorization"] = api_key
        
        resp = requests.get(url, params=params, headers=headers, timeout=15)
        if resp.status_code == 200:
            data = resp.json()
            return data.get("videos", [])
        else:
            print(f"⚠️  Pexels search failed: {resp.status_code} - {resp.text[:200]}")
    except Exception as e:
        print(f"⚠️  Pexels search error: {e}")
    return []

def download_video(video_info: dict, dest_path: Path) -> bool:
    """Download a video file from Pexels video info."""
    try:
        # Find the best quality vertical file
        video_files = video_info.get("video_files", [])
        if not video_files:
            return False
        
        # Prefer vertical, then highest quality
        vertical_files = [f for f in video_files if f.get("width", 0) < f.get("height", 0)]
        if not vertical_files:
            vertical_files = video_files
        
        # Sort by quality (file size approx)
        vertical_files.sort(key=lambda x: x.get("width", 0) * x.get("height", 0), reverse=True)
        
        best_file = vertical_files[0]
        download_url = best_file.get("link")
        
        if not download_url:
            return False
        
        print(f"  📥 Downloading: {best_file.get('width')}x{best_file.get('height')} ({best_file.get('file_type')})")
        
        resp = requests.get(download_url, stream=True, timeout=60)
        if resp.status_code == 200:
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            with open(dest_path, "wb") as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            size_mb = dest_path.stat().st_size / (1024 * 1024)
            print(f"  ✅ Saved: {dest_path.name} ({size_mb:.1f} MB)")
            return True
    except Exception as e:
        print(f"  ❌ Download failed: {e}")
    
    return False

def fetch_daily_footage(num_clips: int = 8) -> list:
    """Fetch and download daily B-roll clips."""
    downloaded = []
    
    # Rotate queries based on day for variety
    day_of_year = int(__import__("datetime").datetime.now().strftime("%j"))
    queries = SEARCH_QUERIES[day_of_year % len(SEARCH_QUERIES):] + SEARCH_QUERIES[:day_of_year % len(SEARCH_QUERIES)]
    
    for query in queries:
        if len(downloaded) >= num_clips:
            break
            
        print(f"🔍 Searching Pexels: '{query}'")
        videos = search_pexels(query, per_page=3)
        
        for video in videos:
            if len(downloaded) >= num_clips:
                break
                
            video_id = video.get("id")
            dest = DOWNLOAD_DIR / f"pexels_{video_id}.mp4"
            
            if dest.exists():
                print(f"  ⏭️  Already exists: {dest.name}")
                downloaded.append({
                    "id": video_id,
                    "query": query,
                    "path": str(dest),
                    "width": video.get("width"),
                    "height": video.get("height"),
                    "duration": video.get("duration"),
                    "url": video.get("url"),
                })
                continue
            
            if download_video(video, dest):
                downloaded.append({
                    "id": video_id,
                    "query": query,
                    "path": str(dest),
                    "width": video.get("width"),
                    "height": video.get("height"),
                    "duration": video.get("duration"),
                    "url": video.get("url"),
                })
    
    return downloaded

def main():
    num_clips = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    
    print(f"🎬 Fetching {num_clips} Pexels clips for daily content...")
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
        print(f"  - {clip['path']} ({clip.get('width')}x{clip.get('height')}, {clip.get('duration')}s)")

if __name__ == "__main__":
    main()
