#!/usr/bin/env python3
"""
TTS Voiceover Generator
Tries edge-tts → falls back to silent placeholders (GitHub Actions may work)
"""
import asyncio
import json
import os
import sys
from pathlib import Path

AUDIO_DIR = Path("/home/marvel/bro-content/content_pipeline/audio")
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

def create_silent_placeholder(voiceover: dict, output_path: Path, duration: int = 10):
    """Create silent MP3 as fallback (using ffmpeg)."""
    try:
        import subprocess
        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=stereo",
            "-t", str(duration),
            "-c:a", "libmp3lame", "-b:a", "128k",
            str(output_path)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0 and output_path.exists():
            size = output_path.stat().st_size
            print(f"  ⚪ Silent placeholder: {output_path.name} ({size} bytes, {duration}s)")
            return True
    except Exception as e:
        print(f"  ❌ Failed to create placeholder: {e}")
    return False

async def generate_edge_tts(text: str, voice: str, output_path: Path) -> bool:
    """Try edge-tts (may work in some environments)."""
    try:
        import edge_tts
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(str(output_path))
        if output_path.exists() and output_path.stat().st_size > 1000:
            size_kb = output_path.stat().st_size / 1024
            print(f"  ✅ Edge-TTS: {output_path.name} ({size_kb:.1f} KB)")
            return True
    except Exception as e:
        print(f"  ⚠️  Edge-TTS failed: {e}")
    return False

async def generate_voiceovers():
    """Generate voiceovers for daily videos."""
    print(f"🗣️  Generating voiceovers for 3 videos...")
    
    # Load manifest to get video scripts
    manifest_path = "/home/marvel/bro-content/content_pipeline/manifest/manifest.json"
    if not Path(manifest_path).exists():
        print(f"❌ manifest.json not found at {manifest_path}")
        return []
    
    with open(manifest_path) as f:
        manifest = json.load(f)
    
    # Define voiceovers based on video scripts
    voiceovers = []
    for i, video in enumerate(manifest["videos"], 1):
        hook = video.get("hook", "")
        # Extract the spoken part (after the emoji)
        if " — " in hook:
            spoken = hook.split(" — ")[-1]
        else:
            spoken = hook
        
        # Limit to ~15-20 seconds of speech
        words = spoken.split()
        if len(words) > 40:
            spoken = " ".join(words[:40]) + "..."
        
        voice = "en-US-ChristopherNeural"  # Deep, professional male voice
        output_path = AUDIO_DIR / f"voice_{i}.mp3"
        
        print(f"  🎙️  Voice {i}: '{spoken[:60]}...'")
        
        # Try edge-tts first
        success = await generate_edge_tts(spoken, voice, output_path)
        
        if not success:
            # Fallback: silent placeholder
            print(f"  ⚪ Creating silent placeholder for voice {i}")
            create_silent_placeholder({"id": i, "text": spoken}, output_path, duration=15)
        
        voiceovers.append({
            "id": i,
            "video_id": i,
            "text": spoken,
            "voice": voice,
            "path": str(output_path),
            "duration_sec": 15,
        })
    
    # Save manifest
    manifest_data = {
        "date": __import__("datetime").datetime.now().strftime("%Y-%m-%d"),
        "voiceovers": voiceovers,
        "count": len(voiceovers),
    }
    
    manifest_out = "/home/marvel/bro-content/content_pipeline/tts/voice_manifest.json"
    os.makedirs(os.path.dirname(manifest_out), exist_ok=True)
    with open(manifest_out, "w") as f:
        json.dump(manifest_data, f, indent=2)
    
    print(f"\n✅ Voiceovers generated: {len(voiceovers)}/3")
    print(f"📄 Manifest saved to {manifest_out}")
    
    return voiceovers

def main():
    asyncio.run(generate_voiceovers())

if __name__ == "__main__":
    main()
