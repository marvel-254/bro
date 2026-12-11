#!/usr/bin/env python3
"""Check for missing drive uploads"""
import json
from pathlib import Path

SUMMARY_PATH = Path("/home/marvel/bro-content/content_pipeline/summary.json")
if SUMMARY_PATH.exists():
    with open(SUMMARY_PATH) as f:
        s = json.load(f)
    for v in s.get("videos", []):
        if not v.get("drive_url"):
            print(f"⚠️  Video {v['id']}: Missing Drive URL")
        else:
            print(f"✅ Video {v['id']}: {v['drive_url'][:60]}...")
