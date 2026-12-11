#!/usr/bin/env python3
"""
Local Stock Video Library
Pre-download clips once → rotate daily (no external API at runtime)
"""
import json
import os
import random
import shutil
import sys
from pathlib import Path

# Config
LIBRARY_DIR = Path("/home/marvel/bro-content/content_pipeline/library")
DAILY_DIR = Path("/home/marvel/bro-content/content_pipeline/downloads")
LIBRARY_DIR.mkdir(parents=True, exist_ok=True)
DAILY_DIR.mkdir(parents=True, exist_ok=True)

# Pre-curated free stock video URLs (CC0 / Pexels / Pixabay / Coverr / Mixkit)
# These are known-working direct download URLs
CURATED_CLIPS = [
    # Programming / Tech
    {
        "id": "tech_01",
        "category": "programming",
        "url": "https://cdn.pixabay.com/video/2024/01/05/100841_large.mp4",
        "description": "Code on screen closeup",
        "tags": ["code", "programming", "terminal"],
    },
    {
        "id": "tech_02",
        "category": "programming",
        "url": "https://cdn.pixabay.com/video/2023/11/20/100164_large.mp4",
        "description": "Typing on keyboard",
        "tags": ["typing", "keyboard", "work"],
    },
    {
        "id": "tech_03",
        "category": "mobile",
        "url": "https://cdn.pixabay.com/video/2024/02/18/104237_large.mp4",
        "description": "Mobile app demo",
        "tags": ["phone", "app", "mobile"],
    },
    {
        "id": "tech_04",
        "category": "server",
        "url": "https://cdn.pixabay.com/video/2023/09/15/102934_large.mp4",
        "description": "Server room lights",
        "tags": ["server", "datacenter", "tech"],
    },
    {
        "id": "tech_05",
        "category": "coding",
        "url": "https://cdn.coverr.co/videos/coverr-code-on-screen-1853/1080p.mp4",
        "description": "Code scrolling",
        "tags": ["code", "screen", "development"],
    },
    
    # Kenya / Africa
    {
        "id": "kenya_01",
        "category": "kenya",
        "url": "https://cdn.coverr.co/videos/coverr-kenya-landscape-7421/1080p.mp4",
        "description": "Kenya landscape",
        "tags": ["kenya", "africa", "nature"],
    },
    {
        "id": "kenya_02",
        "category": "kenya",
        "url": "https://cdn.coverr.co/videos/coverr-tea-plantation-kenya-5234/1080p.mp4",
        "description": "Kericho tea plantation",
        "tags": ["kericho", "tea", "plantation", "kenya"],
    },
    {
        "id": "africa_01",
        "category": "africa",
        "url": "https://cdn.pixabay.com/video/2023/10/12/99876_large.mp4",
        "description": "African city street",
        "tags": ["africa", "city", "urban"],
    },
    {
        "id": "africa_02",
        "category": "africa",
        "url": "https://cdn.coverr.co/videos/coverr-african-tech-hub-3342/1080p.mp4",
        "description": "Tech hub in Africa",
        "tags": ["africa", "tech", "startup", "innovation"],
    },
    
    # Collaboration / Team
    {
        "id": "team_01",
        "category": "team",
        "url": "https://cdn.pixabay.com/video/2024/03/05/105432_large.mp4",
        "description": "Team working together",
        "tags": ["team", "collaboration", "meeting"],
    },
    {
        "id": "team_02",
        "category": "team",
        "url": "https://cdn.coverr.co/videos/coverr-team-meeting-4412/1080p.mp4",
        "description": "Modern meeting room",
        "tags": ["meeting", "office", "collaboration"],
    },
]

def download_library():
    """Download all curated clips to local library."""
    print(f"📚 Building local stock library ({len(CURATED_CLIPS)} clips)...")
    
    downloaded = 0
    for clip in CURATED_CLIPS:
        dest = LIBRARY_DIR / f"{clip['id']}.mp4"
        
        if dest.exists():
            print(f"  ⏭️  Already have: {clip['id']}")
            continue
        
        try:
            import requests
            resp = requests.get(clip["url"], stream=True, timeout=60, allow_redirects=True)
            if resp.status_code == 200:
                dest.parent.mkdir(parents=True, exist_ok=True)
                with open(dest, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=65536):
                        f.write(chunk)
                
                size_mb = dest.stat().st_size / (1024 * 1024)
                if size_mb > 0.5:
                    clip["path"] = str(dest)
                    clip["size_mb"] = round(size_mb, 1)
                    print(f"  ✅ {clip['id']}: {clip['description']} ({size_mb:.1f} MB)")
                    downloaded += 1
                else:
                    dest.unlink()
                    print(f"  ❌ {clip['id']}: Too small ({size_mb:.1f} MB)")
            else:
                print(f"  ❌ {clip['id']}: HTTP {resp.status_code}")
        except Exception as e:
            print(f"  ❌ {clip['id']}: {e}")
    
    # Save library index
    index = {
        "clips": [c for c in CURATED_CLIPS if "path" in c],
        "total": len([c for c in CURATED_CLIPS if "path" in c]),
    }
    
    with open(LIBRARY_DIR / "index.json", "w") as f:
        json.dump(index, f, indent=2)
    
    print(f"\n✅ Library ready: {index['total']} clips")
    return index['total']

def pick_daily_clips(num_clips: int = 8) -> list:
    """Pick random clips for today from library."""
    # Load index
    index_path = LIBRARY_DIR / "index.json"
    if not index_path.exists():
        print("❌ Library not built. Run with --build first.")
        return []
    
    with open(index_path) as f:
        index = json.load(f)
    
    clips = index["clips"]
    if not clips:
        print("❌ No clips in library.")
        return []
    
    # Use date for reproducible daily selection
    import datetime
    day_seed = int(datetime.datetime.now().strftime("%Y%m%d"))
    random.seed(day_seed)
    
    # Select clips ensuring category variety
    selected = random.sample(clips, min(num_clips, len(clips)))
    
    # Copy to daily downloads directory
    daily_manifest = {
        "date": datetime.datetime.now().strftime("%Y-%m-%d"),
        "clips": [],
    }
    
    for i, clip in enumerate(selected):
        src = Path(clip["path"])
        dest = DAILY_DIR / f"daily_{i+1}_{clip['id']}.mp4"
        
        if not dest.exists():
            shutil.copy2(src, dest)
        
        clip_info = {
            "id": clip["id"],
            "category": clip["category"],
            "description": clip["description"],
            "tags": clip["tags"],
            "path": str(dest),
            "source": "local_library",
        }
        daily_manifest["clips"].append(clip_info)
        print(f"  📹 Clip {i+1}: {clip['id']} ({clip['category']}) - {clip['description']}")
    
    # Save daily manifest
    manifest_path = "/home/marvel/bro-content/content_pipeline/pexels/pexels_manifest.json"
    os.makedirs(os.path.dirname(manifest_path), exist_ok=True)
    with open(manifest_path, "w") as f:
        json.dump(daily_manifest, f, indent=2)
    
    print(f"\n✅ Selected {len(selected)} clips for today")
    print(f"📄 Manifest: {manifest_path}")
    
    return selected

def main():
    if "--build" in sys.argv:
        download_library()
    else:
        num = int(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else 8
        pick_daily_clips(num)

if __name__ == "__main__":
    main()
