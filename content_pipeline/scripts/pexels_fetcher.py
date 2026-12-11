#!/usr/bin/env python3
"""
Stock Video Fetcher
Uses local pool of synthetic clips (expandable with real clips manually)
"""
import json
import os
import random
import sys
from pathlib import Path

POOL_DIR = Path("/home/marvel/bro-content/content_pipeline/pool")
DOWNLOAD_DIR = Path("/home/marvel/bro-content/content_pipeline/downloads")
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

def load_pool():
    """Load local stock pool."""
    index_path = POOL_DIR / "index.json"
    if not index_path.exists():
        print("❌ Pool not built. Run stock_pool.py first.")
        sys.exit(1)
    
    with open(index_path) as f:
        return json.load(f)

def pick_daily_clips(num_clips: int = 8) -> list:
    """Pick clips for today (rotating from pool)."""
    pool = load_pool()
    clips = pool["clips"]
    
    if not clips:
        print("❌ No clips in pool.")
        return []
    
    # Use date for reproducible daily selection
    import datetime
    day_seed = int(datetime.datetime.now().strftime("%Y%m%d"))
    random.seed(day_seed)
    
    # Pick random clips (with replacement if pool smaller)
    selected = random.choices(clips, k=num_clips)
    
    # Copy to daily downloads directory
    daily_manifest = {
        "date": datetime.datetime.now().strftime("%Y-%m-%d"),
        "clips": [],
    }
    
    for i, clip in enumerate(selected):
        src = Path(clip["path"])
        dest = DOWNLOAD_DIR / f"daily_{i+1}_{clip['id']}.mp4"
        
        if not dest.exists():
            import shutil
            shutil.copy2(src, dest)
        
        clip_info = {
            "id": clip["id"],
            "category": clip["category"],
            "description": clip["text"] if "text" in clip else clip.get("description", clip["id"]),
            "tags": [clip["category"]],
            "path": str(dest),
            "source": "local_pool",
        }
        daily_manifest["clips"].append(clip_info)
        print(f"  📹 Clip {i+1}: {clip['id']} ({clip['category']})")
    
    # Save manifest
    manifest_path = "/home/marvel/bro-content/content_pipeline/pexels/pexels_manifest.json"
    os.makedirs(os.path.dirname(manifest_path), exist_ok=True)
    with open(manifest_path, "w") as f:
        json.dump(daily_manifest, f, indent=2)
    
    print(f"\n✅ Selected {len(selected)} clips for today")
    print(f"📄 Manifest: {manifest_path}")
    
    return selected

def main():
    num = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    pick_daily_clips(num)

if __name__ == "__main__":
    main()
