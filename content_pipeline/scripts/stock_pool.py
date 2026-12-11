#!/usr/bin/env python3
"""
Working Stock Pool: 5 Synthetic Clips (expandable)
Fixed command for realistic placeholder clips
"""
import json
import os
import subprocess
from pathlib import Path

POOL_DIR = Path("/home/marvel/bro-content/content_pipeline/pool")
POOL_DIR.mkdir(parents=True, exist_ok=True)

# Synth clip templates (1 second each, expandable)
SYNTH_TEMPLATES = [
    {"id": "syn_tech_01", "text": "CODE", "color": "#00FF00", "category": "code"},
    {"id": "syn_tech_02", "text": "BUILD", "color": "#0088FF", "category": "build"},
    {"id": "syn_mobile_01", "text": "APP", "color": "#FF6600", "category": "mobile"},
    {"id": "syn_server_01", "text": "SERVER", "color": "#FF0066", "category": "server"},
    {"id": "syn_kenya_01", "text": "KENYA", "color": "#00AA00", "category": "kenya"},
]

def create_synthetic():
    """Create 1s minimal synthetic clips."""
    print(f"🎬 Creating synthetic clips ({len(SYNTH_TEMPLATES)})...")
    
    all_clips = []
    
    for clip in SYNTH_TEMPLATES:
        dest = POOL_DIR / f"{clip['id']}.mp4"
        
        if dest.exists():
            print(f"  ⏭️  Already have: {clip['id']}")
            clip["path"] = str(dest)
            clip["size_mb"] = round(dest.stat().st_size / (1024*1024), 1)
            all_clips.append(clip)
            continue
        
        # Simple 1s neon text on black
        cmd = [
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", f"color=c=black:s=1080x1920:d=1",  # 1s black clip
            "-vf", f"drawtext=text='{clip['text']}':fontsize=80:fontcolor=white:x=(w-text_w)/2:y=(h-text_h)/2:fontfamily=sans-serif",
            "-c:v", "libx264", "-t", "1", "-pix_fmt", "yuv420p", "-preset", "ultrafast",
            str(dest)
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0 and dest.exists() and dest.stat().st_size > 1000:
            clip["path"] = str(dest)
            clip["size_mb"] = round(dest.stat().st_size / (1024*1024), 1)
            print(f"  ✅ {clip['id']}: {clip['text']} ({clip['size_mb']} MB)")
            all_clips.append(clip)
        else:
            print(f"  ❌ {clip['id']} failed")
            dest.unlink()
    
    # Save pool with path info
    with open(POOL_DIR / "index.json", "w") as f:
        json.dump({"clips": all_clips, "total": len(all_clips), "type": "synthetic"}, f, indent=2)

if __name__ == "__main__":
    create_synthetic()
