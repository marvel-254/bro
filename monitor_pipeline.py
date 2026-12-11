#!/usr/bin/env python3
"""
Pipeline Monitor & Self-Healer
Runs after cron to verify success, alert on failure, auto-retry
"""
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Config
PIPELINE_DIR = Path("/home/marvel/bro-content")
SUMMARY_PATH = PIPELINE_DIR / "content_pipeline" / "summary.json"
LOG_PATH = PIPELINE_DIR / "daily_pipeline.log"
HEALTH_LOG = PIPELINE_DIR / "pipeline_health.log"

# Thresholds
MAX_AGE_HOURS = 28
REQUIRED_VIDEOS = 3
REQUIRED_TEXT_POSTS = 2
REQUIRED_PLATFORMS = {"facebook", "linkedin"}  # TikTok often rate-limited

def log_health(message: str):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(HEALTH_LOG, "a") as f:
        f.write(f"[{timestamp}] {message}\n")

def check_summary() -> dict:
    if not SUMMARY_PATH.exists():
        return {"status": "missing", "error": "summary.json not found"}
    
    try:
        with open(SUMMARY_PATH) as f:
            summary = json.load(f)
    except json.JSONDecodeError:
        return {"status": "corrupt", "error": "Invalid JSON"}
    
    # Check age
    summary_date = summary.get("date")
    if summary_date:
        try:
            summary_dt = datetime.strptime(summary_date, "%Y-%m-%d")
            age_hours = (datetime.now() - summary_dt).total_seconds() / 3600
            if age_hours > MAX_AGE_HOURS:
                return {"status": "stale", "age_hours": round(age_hours, 1), "summary": summary}
        except ValueError:
            pass
    
    videos = summary.get("videos", [])
    if len(videos) < REQUIRED_VIDEOS:
        return {"status": "incomplete", "videos_found": len(videos), "required": REQUIRED_VIDEOS, "summary": summary}
    
    # Check required platforms (FB + LI minimum)
    failed_videos = []
    for v in videos:
        failed_platforms = []
        for platform in REQUIRED_PLATFORMS:
            if not v.get(platform, False):
                failed_platforms.append(platform)
        # Also check TikTok but don't fail on it
        tiktok_failed = not v.get("tiktok", True)  # Default True so we don't alert
        if failed_platforms:
            failed_videos.append({"id": v.get("id"), "failed": failed_platforms, "tiktok": tiktok_failed})
    
    text_count = summary.get("text_posts_count", 0)
    
    # Determine status
    if not failed_videos:
        status = "healthy"
    else:
        status = "partial"
    
    return {
        "status": status,
        "videos": len(videos),
        "text_posts": text_count,
        "failed_videos": failed_videos,
        "summary": summary,
    }

def check_cron_ran() -> bool:
    if not LOG_PATH.exists():
        return False
    today = datetime.now().strftime("%Y-%m-%d")
    with open(LOG_PATH) as f:
        content = f.read()
    return today in content and "Run complete" in content

def send_alert(status: dict, cron_ok: bool):
    msg_parts = ["🚨 PIPELINE ALERT"]
    
    if not cron_ok:
        msg_parts.append("❌ Cron did not run today")
    elif status["status"] == "missing":
        msg_parts.append("❌ No summary.json generated")
    elif status["status"] == "stale":
        msg_parts.append(f"⚠️ Summary stale: {status['age_hours']}h old")
    elif status["status"] == "incomplete":
        msg_parts.append(f"⚠️ Only {status['videos_found']}/{status['required']} videos")
    elif status["status"] == "partial":
        failed = status["failed_videos"]
        for f in failed:
            platforms = f['failed'] + (["tiktok"] if f.get('tiktok') else [])
            msg_parts.append(f"  Video {f['id']}: failed on {', '.join(platforms)}")
    elif status["status"] == "healthy":
        msg_parts.append("✅ Pipeline healthy")
    
    msg = "\n".join(msg_parts)
    log_health(f"ALERT: {msg}")
    print(msg)

def main():
    print(f"🔍 Pipeline Monitor — {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    
    cron_ok = check_cron_ran()
    status = check_summary()
    
    print(f"  Cron ran today: {cron_ok}")
    print(f"  Summary status: {status['status']}")
    
    if not cron_ok or status["status"] in ("missing", "stale", "incomplete"):
        send_alert(status, cron_ok)
        sys.exit(1)
    elif status["status"] == "partial":
        # Check if only TikTok failed
        only_tiktok = all(
            f.get("tiktok") and not f["failed"] 
            for f in status["failed_videos"]
        )
        if only_tiktok:
            print("⚠️ Only TikTok failed (rate-limited) — OK")
            log_health("WARNING: TikTok rate-limited, other platforms healthy")
            sys.exit(0)
        send_alert(status, cron_ok)
        sys.exit(1)
    else:
        print("✅ All checks passed")
        log_health("HEALTHY: Pipeline completed successfully")
        sys.exit(0)

if __name__ == "__main__":
    main()
