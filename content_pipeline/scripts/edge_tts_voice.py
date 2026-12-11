#!/usr/bin/env python3
"""
Edge TTS Free Voiceover Generator
Uses Microsoft Edge's neural voices (free, no API key)
"""
import asyncio
import json
import os
import sys
from pathlib import Path

try:
    import edge_tts
except ImportError:
    print("❌ edge-tts not installed. Run: pip install edge-tts")
    sys.exit(1)

# Config
AUDIO_DIR = Path("/home/marvel/bro-content/content_pipeline/audio")
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

# Voice mapping by style
VOICES = {
    "energetic": "en-US-ChristopherNeural",    # Upbeat, energetic male
    "educational": "en-US-JennyNeural",        # Clear, professional female
    "inspirational": "en-US-AriaNeural",       # Warm, inspiring female
    "default": "en-US-GuyNeural",              # Neutral male
}

# Default voice settings
DEFAULT_RATE = "+0%"
DEFAULT_VOLUME = "+0%"

async def generate_voiceover(text: str, output_path: Path, style: str = "default", rate: str = None, volume: str = None) -> bool:
    """Generate voiceover using edge-tts."""
    voice = VOICES.get(style, VOICES["default"])
    rate = rate or DEFAULT_RATE
    volume = volume or DEFAULT_VOLUME
    
    try:
        communicate = edge_tts.Communicate(text, voice, rate=rate, volume=volume)
        await communicate.save(str(output_path))
        
        size_kb = output_path.stat().st_size / 1024
        print(f"  ✅ Generated: {output_path.name} ({size_kb:.1f} KB) — voice: {voice}")
        return True
    except Exception as e:
        print(f"  ❌ Failed: {e}")
        return False

def load_hooks() -> list:
    """Load video hooks from manifest or scripts."""
    # Try manifest first
    manifest_path = "/home/marvel/bro-content/content_pipeline/manifest/manifest.json"
    if os.path.exists(manifest_path):
        with open(manifest_path) as f:
            manifest = json.load(f)
            return manifest.get("videos", [])
    
    # Fallback: load individual hook files
    hooks = []
    scripts_dir = "/home/marvel/bro-content/content_pipeline/scripts"
    for i in range(1, 4):
        hook_path = f"{scripts_dir}/hook_{i}.json"
        if os.path.exists(hook_path):
            with open(hook_path) as f:
                hooks.append(json.load(f))
    
    return hooks

async def generate_all_voiceovers():
    """Generate voiceovers for all daily videos."""
    hooks = load_hooks()
    
    if not hooks:
        print("⚠️  No hooks found. Run content_planner.py first.")
        return
    
    print(f"🗣️  Generating voiceovers for {len(hooks)} videos...")
    
    results = []
    for hook_data in hooks:
        video_id = hook_data.get("id", 1)
        hook_text = hook_data.get("hook", "")
        style = hook_data.get("style", "default")
        
        # Create script: hook + CTA
        cta = hook_data.get("cta", "Learn more at bro.omixsystems.store")
        full_script = f"{hook_text} {cta}"
        
        output_path = AUDIO_DIR / f"voice_{video_id}.mp3"
        
        success = await generate_voiceover(full_script, output_path, style)
        results.append({
            "video_id": video_id,
            "text": full_script,
            "audio_path": str(output_path),
            "style": style,
            "success": success,
        })
    
    # Save manifest
    voice_manifest = {
        "date": __import__("datetime").datetime.now().strftime("%Y-%m-%d"),
        "voiceovers": results,
    }
    
    manifest_path = "/home/marvel/bro-content/content_pipeline/tts/voice_manifest.json"
    os.makedirs(os.path.dirname(manifest_path), exist_ok=True)
    
    with open(manifest_path, "w") as f:
        json.dump(voice_manifest, f, indent=2)
    
    print(f"\n✅ Voiceovers generated: {sum(1 for r in results if r['success'])}/{len(results)}")
    print(f"📄 Manifest saved to {manifest_path}")

def main():
    asyncio.run(generate_all_voiceovers())

if __name__ == "__main__":
    main()
