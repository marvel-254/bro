#!/usr/bin/env python3
"""
Kling AI Free Tier Client
166 credits/day free - enough for 2-3 clips daily
"""
import json
import os
import requests
import sys
import time
from pathlib import Path

# Config
AI_CLIPS_DIR = Path("/home/marvel/bro-content/content_pipeline/ai_clips")
AI_CLIPS_DIR.mkdir(parents=True, exist_ok=True)

# Kling API endpoints (via kling.ai or fal.ai)
KLING_BASE_URL = "https://api.kling.ai/v1"  # Direct API
FAL_BASE_URL = "https://fal.run"  # Alternative gateway

# Prompt templates for BRO
KLING_PROMPTS = [
    # Prompt 1: UI/Phone mockup
    "Professional mobile app UI demo, clean messaging interface with chat bubbles, smooth scrolling, modern dark/light theme toggle, phone screen recording style, 9:16 vertical, high quality",
    
    # Prompt 2: Code/deployment
    "Developer terminal showing git commit, deployment to Kubernetes, logs streaming, green success messages, coding workflow, vertical 9:16, cinematic lighting",
    
    # Prompt 3: Kenya/Africa tech
    "Kericho Kenya landscape, tea plantations, modern tech office, young African developers coding on laptops, sunlight, hopeful atmosphere, 9:16 vertical, cinematic",
]

def generate_kling_direct(prompt: str, api_key: str, duration: int = 5) -> dict:
    """Generate video via Kling direct API."""
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    
    payload = {
        "model": "kling-v1-5",
        "prompt": prompt,
        "duration": duration,
        "aspect_ratio": "9:16",
        "cfg_scale": 0.5,
    }
    
    try:
        # Submit job
        resp = requests.post(f"{KLING_BASE_URL}/videos/text2video", json=payload, headers=headers, timeout=30)
        if resp.status_code != 200:
            return {"error": f"Submit failed: {resp.status_code} - {resp.text}"}
        
        job_id = resp.json().get("data", {}).get("task_id")
        if not job_id:
            return {"error": "No task_id returned"}
        
        # Poll for completion
        for _ in range(60):  # Max 5 minutes
            time.sleep(5)
            status_resp = requests.get(f"{KLING_BASE_URL}/videos/status/{job_id}", headers=headers, timeout=15)
            if status_resp.status_code == 200:
                data = status_resp.json()
                if data.get("data", {}).get("task_status") == "succeed":
                    video_url = data["data"]["task_result"]["videos"][0]["url"]
                    return {"video_url": video_url, "job_id": job_id}
                elif data.get("data", {}).get("task_status") == "failed":
                    return {"error": "Generation failed"}
        
        return {"error": "Timeout waiting for generation"}
    
    except Exception as e:
        return {"error": str(e)}

def generate_via_fal(prompt: str, api_key: str) -> dict:
    """Generate via fal.ai (supports Kling, Luma, Pika, Runway)."""
    headers = {
        "Authorization": f"Key {api_key}",
        "Content-Type": "application/json",
    }
    
    # Use Kling on fal.ai
    payload = {
        "prompt": prompt,
        "aspect_ratio": "9:16",
        "duration": "5",
    }
    
    try:
        resp = requests.post(
            "https://fal.run/fal-ai/kling-video/v1/standard/text-to-video",
            json=payload, headers=headers, timeout=30
        )
        if resp.status_code == 200:
            data = resp.json()
            video_url = data.get("video", {}).get("url")
            if video_url:
                return {"video_url": video_url}
        return {"error": f"fal.ai failed: {resp.status_code} - {resp.text}"}
    except Exception as e:
        return {"error": str(e)}

def download_video(url: str, dest: Path) -> bool:
    """Download generated video."""
    try:
        resp = requests.get(url, stream=True, timeout=60)
        if resp.status_code == 200:
            dest.parent.mkdir(parents=True, exist_ok=True)
            with open(dest, "wb") as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    f.write(chunk)
            size_mb = dest.stat().st_size / (1024 * 1024)
            print(f"  ✅ Downloaded: {dest.name} ({size_mb:.1f} MB)")
            return True
    except Exception as e:
        print(f"  ❌ Download failed: {e}")
    return False

def generate_daily_ai_clips(num_clips: int = 2) -> list:
    """Generate daily AI clips using available API."""
    api_key = os.getenv("KLING_API_KEY") or os.getenv("FAL_API_KEY")
    
    if not api_key:
        print("⚠️  No KLING_API_KEY or FAL_API_KEY set. Skipping AI clip generation.")
        print("   Add to GitHub Actions secrets or .env file.")
        return []
    
    use_fal = bool(os.getenv("FAL_API_KEY"))
    results = []
    
    for i in range(min(num_clips, len(KLING_PROMPTS))):
        prompt = KLING_PROMPTS[i]
        print(f"\n🤖 Generating AI clip {i+1}/{num_clips}: {prompt[:60]}...")
        
        if use_fal:
            result = generate_via_fal(prompt, api_key)
        else:
            result = generate_kling_direct(prompt, api_key, duration=5)
        
        if "video_url" in result:
            dest = AI_CLIPS_DIR / f"kling_clip_{i+1}.mp4"
            if download_video(result["video_url"], dest):
                results.append({
                    "id": i+1,
                    "prompt": prompt,
                    "path": str(dest),
                    "video_url": result["video_url"],
                    "job_id": result.get("job_id"),
                })
        else:
            print(f"  ❌ Generation failed: {result.get('error')}")
            results.append({
                "id": i+1,
                "prompt": prompt,
                "error": result.get("error"),
            })
    
    return results

def main():
    num_clips = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    
    print(f"🤖 Generating {num_clips} Kling AI clips...")
    clips = generate_daily_ai_clips(num_clips)
    
    # Save manifest
    manifest = {
        "date": __import__("datetime").datetime.now().strftime("%Y-%m-%d"),
        "clips": clips,
        "count": len([c for c in clips if "path" in c]),
    }
    
    manifest_path = "/home/marvel/bro-content/content_pipeline/kling/kling_manifest.json"
    os.makedirs(os.path.dirname(manifest_path), exist_ok=True)
    
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
    
    print(f"\n✅ Generated {manifest['count']} AI clips")
    print(f"📄 Manifest saved to {manifest_path}")

if __name__ == "__main__":
    main()
