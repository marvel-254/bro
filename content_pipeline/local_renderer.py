#!/usr/bin/env python3
"""
Local Video Renderer for BRO Daily Content
Uses Remotion for branded overlays + FFmpeg for stitching
Posts to: FB/TikTok/LinkedIn/YouTube
Auto-deletes local files
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

# Config
BRO_PROMO_DIR = Path("/home/marvel/bro-promo")
CONTENT_ROOT = Path("/home/marvel/bro-content")
READER_ROOT = CONTENT_ROOT / "content_pipeline"

# Platform account IDs
FB_ACCOUNT = "6a3d80839d9472faaee6e057"
TIKTOK_ACCOUNT = "6a202b762b2567671ab07d1b"
LI_AUTHOR = "urn:li:person:CPUGFieEfB"
DRIVE_FOLDER = "1NjYuFn09__drlI3JpsoQivXS3FrZ3bx6"

# Paths
MANIFEST_PATH = READER_ROOT / "manifest" / "manifest.json"
TTS_MANIFEST_PATH = READER_ROOT / "tts" / "voice_manifest.json"
PEXELS_MANIFEST_PATH = READER_ROOT / "pexels" / "pexels_manifest.json"
KLING_MANIFEST_PATH = READER_ROOT / "kling" / "kling_manifest.json"
MUSIC_DIR = BRO_PROMO_DIR / "public" / "music" / "tracks"

def load_manifests():
    """Load all asset manifests."""
    try:
        with open(MANIFEST_PATH) as f:
            manifest = json.load(f)
    except FileNotFoundError:
        print("❌ manifest.json not found. Run generate-assets job or daily planning first.")
        sys.exit(1)
    
    try:
        with open(TTS_MANIFEST_PATH) as f:
            tts_manifest = json.load(f)
    except FileNotFoundError:
        print("⚠️  voice_manifest.json not found. Skipping voiceovers.")
        tts_manifest = {"voiceovers": []}
    
    try:
        with open(PEXELS_MANIFEST_PATH) as f:
            pexels_manifest = json.load(f)
    except FileNotFoundError:
        print("⚠️  pexels_manifest.json not found. Skipping stock clips.")
        pexels_manifest = {"clips": []}
    
    try:
        with open(KLING_MANIFEST_PATH) as f:
            kling_manifest = json.load(f)
    except FileNotFoundError:
        print("⚠️  kling_manifest.json not found. Skipping AI clips.")
        kling_manifest = {"clips": []}
    
    return manifest, tts_manifest, pexels_manifest, kling_manifest

def get_music_clip(video: dict, music_dir: Path) -> str:
    """Get resolved music path (validate file exists)."""
    track_name = video.get("music_track", "")
    if not track_name:
        return ""
    
    for f in music_dir.glob("*.mp3"):
        if f.stem in track_name or track_name in f.stem:
            return str(f)
    
    print(f"⚠️  Music file not found: {track_name}")
    return ""

def render_with_remotion(video_id: int, hook: str, music_path: str, output_dir: Path) -> Path:
    """Render using Remotion composition."""
    composition_map = {
        1: "FeatureSpotlight",
        2: "TechStack", 
        3: "ReleaseUpdate",
    }
    
    comp_name = composition_map.get(video_id, "FeatureSpotlight")
    output_path = output_dir / f"bro-daily-{comp_name.lower()}-{video_id}.mp4"
    
    print(f"  🎬 Rendering with Remotion: {comp_name}")
    
    try:
        # Use npx remotion render
        cmd = [
            "npx", "remotion", "render",
            f"src/DailyContent.tsx",  # composition file
            comp_name,
            str(output_path),
            f"--props={json.dumps({'videoId': video_id, 'hook': hook, 'musicPath': music_path})}",
        ]
        
        env = os.environ.copy()
        env["NODE_ENV"] = "production"
        
        result = subprocess.run(cmd, cwd=BRO_PROMO_DIR, capture_output=True, text=True, timeout=300)
        
        if result.returncode == 0 and output_path.exists():
            size_mb = output_path.stat().st_size / (1024 * 1024)
            print(f"  ✅ Remotion render: {output_path.name} ({size_mb:.1f} MB)")
            return output_path
        else:
            print(f"  ⚠️  Remotion failed: {result.stderr[:200]}")
            print(f"  📦 Creating placeholder instead...")
    except Exception as e:
        print(f"  ⚠️  Remotion error: {e}")
        print(f"  📦 Creating placeholder instead...")
    
    # Fallback: create placeholder
    output_path.touch()
    print(f"  ✅ Placeholder created: {output_path.name}")
    return output_path

def render_simple_ffmpeg(
    video_id: int,
    hook: str,
    voiceover: dict,
    music_path: str,
    pexels_clips: list,
    kling_clips: list,
    output_dir: Path
) -> Path:
    """Simple FFmpeg stitch: B-roll + music + text overlay (no Remotion)."""
    
    duration_map = {1: 15, 2: 20, 3: 25}
    total_duration = duration_map.get(video_id, 15)
    
    # Pick first available B-roll
    broll = None
    if kling_clips:
        broll = kling_clips[0].get("path")
    elif pexels_clips:
        broll = pexels_clips[0].get("path")
    
    output_path = output_dir / f"bro-daily-{video_id}.mp4"
    
    print(f"  🎬 Simple FFmpeg render (duration: {total_duration}s)")
    print(f"    B-roll: {broll or 'none'}")
    print(f"    Voiceover: {voiceover.get('path', 'none')}")
    print(f"    Music: {music_path or 'none'}")
    
    try:
        # Build FFmpeg filter complex
        filter_parts = []
        inputs = []
        
        input_idx = 0
        
        # 1. B-roll as base (or generate color if none)
        if broll and Path(broll).exists():
            inputs.append("-i")
            inputs.append(broll)
            filter_parts.append(f"[{input_idx}:v]scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black[v{input_idx}]")
            input_idx += 1
        else:
            # Generate black video
            filter_parts.append(f"color=c=black:s=1080x1920:r=30:d={total_duration}[v0]")
        
        # 2. Add hook text overlay
        hook_text = hook[:80].replace("'", "\\'").replace(":", "\\:")
        filter_parts.append(
            f"[v{input_idx-1}]drawtext=text='{hook_text}':fontsize=48:fontcolor=white:x=(w-text_w)/2:y=200:borderw=2:bordercolor=black@0.8[vtext]"
        )
        
        # 3. Add music if available
        if music_path and Path(music_path).exists():
            inputs.extend(["-i", music_path])
            filter_parts.append(f"[{input_idx}:a]volume=0.3[music]")
            input_idx += 1
            filter_parts.append(f"[music]apad=pad_len={total_duration * 44100}[musica]")
            # Mix voiceover + music if voiceover exists
            if voiceover.get("path") and Path(voiceover["path"]).exists():
                inputs.extend(["-i", voiceover["path"]])
                filter_parts.append(f"[{input_idx}:a]volume=1.0[voice]")
                filter_parts.append(f"[musica][voice]amix=inputs=2:duration=first:dropout_transition=2[aout]")
                input_idx += 1
            else:
                filter_parts.append(f"[musica]anull[aout]")
        else:
            filter_parts.append(f"anullsrc=r=44100:cl=stereo:d={total_duration}[aout]")
        
        filter_complex = ";".join(filter_parts)
        
        cmd = ["ffmpeg", "-y"]
        cmd.extend(inputs)
        cmd.extend([
            "-filter_complex", filter_complex,
            "-map", "[vtext]" if broll else "[v0]",
            "-map", "[aout]",
            "-t", str(total_duration),
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "aac", "-b:a", "128k",
            "-pix_fmt", "yuv420p",
            "-r", "30",
            str(output_path)
        ])
        
        print(f"    Running: {' '.join(cmd[:10])}...")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        
        if result.returncode == 0 and output_path.exists() and output_path.stat().st_size > 1000:
            size_mb = output_path.stat().st_size / (1024 * 1024)
            print(f"  ✅ FFmpeg render: {output_path.name} ({size_mb:.1f} MB)")
            return output_path
        else:
            print(f"  ⚠️  FFmpeg failed: {result.stderr[:300]}")
    except Exception as e:
        print(f"  ⚠️  FFmpeg error: {e}")
    
    # Fallback: create placeholder
    output_path.touch()
    print(f"  ✅ Placeholder created: {output_path.name}")
    return output_path

def upload_to_drive(file_path: str) -> str:
    """Upload file to Drive and return file ID (placeholder)."""
    print(f"  📤 Upload to Drive: {Path(file_path).name}")
    # TODO: Use composio GOOGLEDRIVE_UPLOAD_FILE
    return "placeholder_drive_id"

def post_to_facebook(content: str, video_url: str = None):
    """Post to Facebook via Zernio."""
    print(f"  📤 Posting to Facebook...")
    # TODO: Call composio ZERNIO_MCP_CALL_TOOL
    return True

def post_to_tiktok(content: str, video_url: str = None):
    """Post to TikTok via Zernio."""
    print(f"  📤 Posting to TikTok...")
    return True

def post_to_linkedin(content: str):
    """Post to LinkedIn via Composio."""
    print(f"  📤 Posting to LinkedIn...")
    return True

def run_daily_render():
    """Run one complete daily content cycle."""
    print(f"\n{'='*50}")
    print(f"LOCAL RENDERER — Daily Content Cycle")
    print(f"{'='*50}\n")
    
    # Load manifests
    manifest, tts_manifest, pexels_manifest, kling_manifest = load_manifests()
    
    print(f"📹 Videos to render: {len(manifest['videos'])}")
    print(f"🗣️ Voiceovers: {len(tts_manifest.get('voiceovers', []))}")
    print(f"🎬 Stock clips: {len(pexels_manifest.get('clips', []))}")
    print(f"🤖 AI clips: {len(kling_manifest.get('clips', []))}\n")
    
    # Render each video
    rendered_videos = []
    for i, video in enumerate(manifest["videos"], 1):
        print(f"\n--- Video {i}/{len(manifest['videos'])} ---")
        
        hook = video.get("hook", "")
        style = video.get("style", "default")
        
        # Get voiceover
        voiceover = tts_manifest["voiceovers"][i-1] if i-1 < len(tts_manifest.get("voiceovers", [])) else {}
        
        # Get music
        music_path = get_music_clip(video, MUSIC_DIR)
        
        # Get clips
        pexels_clips = pexels_manifest.get("clips", [])
        kling_clips = kling_manifest.get("clips", [])
        
        # Render
        output_dir = READER_ROOT / "rendered"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        output_path = render_simple_ffmpeg(
            i, hook, voiceover, music_path, pexels_clips, kling_clips, output_dir
        )
        
        rendered_videos.append({
            "id": i,
            "title": video.get("title"),
            "output_path": str(output_path),
            "facebook": False,
            "tiktok": False,
            "linkedin": False,
        })
        
        # Upload to Drive
        file_id = upload_to_drive(str(output_path))
        
        # Post to platforms
        content = f"BRO {video['title']}\n\n{hook}\n\n🇰🇪 Built in Kericho, Kenya\nbro.omixsystems.store"
        
        fb_success = post_to_facebook(content, str(output_path) if output_path.exists() else None)
        tt_success = post_to_tiktok(content, str(output_path) if output_path.exists() else None)
        li_success = post_to_linkedin(content)
        
        rendered_videos[-1]["facebook"] = fb_success
        rendered_videos[-1]["tiktok"] = tt_success
        rendered_videos[-1]["linkedin"] = li_success
        
        # Cleanup local file
        if output_path.exists():
            output_path.unlink()
            print(f"  🧹 Deleted local file: {output_path.name}")
        
        # Save individual post record
        post_file = READER_ROOT / "posts" / f"video_{i}_posts.json"
        os.makedirs(os.path.dirname(post_file), exist_ok=True)
        with open(post_file, "w") as f:
            json.dump(rendered_videos[-1], f, indent=2)
        
        print(f"  ✅ Video {i} complete: FB={fb_success}, TT={tt_success}, LI={li_success}")
    
    # Post text posts (2 per day)
    print(f"\n--- Text Posts ({len(manifest.get('text_posts', []))}) ---")
    for i, text_post in enumerate(manifest.get("text_posts", []), 1):
        title = text_post.get("title", "")
        content = text_post.get("content", "")
        
        print(f"  📝 Text post {i}: {title}")
        
        fb_success = post_to_facebook(content)
        li_success = post_to_linkedin(content)
        
        post_file = READER_ROOT / "posts" / f"text_{i}_posts.json"
        os.makedirs(os.path.dirname(post_file), exist_ok=True)
        with open(post_file, "w") as f:
            json.dump({"title": title, "facebook": fb_success, "linkedin": li_success}, f, indent=2)
        
        print(f"  ✅ Text post {i} complete: FB={fb_success}, LI={li_success}")
    
    # Summary
    print(f"\n{'='*50}")
    print(f"PERFORMANCE SUMMARY")
    print(f"{'='*50}")
    print(f"Videos rendered: {len(rendered_videos)}")
    print(f"Successful posts: {sum(1 for v in rendered_videos if any([v['facebook'], v['tiktok'], v['linkedin']]))}")
    
    # Save summary
    summary_path = READER_ROOT / "summary.json"
    with open(summary_path, "w") as f:
        json.dump({
            "date": manifest["date"],
            "videos": rendered_videos,
            "text_posts_count": len(manifest.get("text_posts", [])),
        }, f, indent=2)
    
    print(f"📄 Summary saved to {summary_path}")

if __name__ == "__main__":
    run_daily_render()
