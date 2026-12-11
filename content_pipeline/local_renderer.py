#!/usr/bin/env python3
"""
Local Video Renderer for BRO Daily Content
Uses FFmpeg for stitching + Composio for posting with retry logic
Posts to: FB/TikTok/LinkedIn/YouTube
Auto-deletes local files
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

# ── Config ──────────────────────────────────────────────────────
COMPOSIO = "/home/marvel/.local/bin/composio"
WORKDIR = "/home/marvel/althea_bots"  # Composio only accepts files here
BRO_PROMO_DIR = Path("/home/marvel/bro-promo")
CONTENT_ROOT = Path("/home/marvel/bro-content")
READER_ROOT = CONTENT_ROOT / "content_pipeline"

# Platform account IDs
FB_ACCOUNT = "6a3d80839d9472faaee6e057"
TIKTOK_ACCOUNT = "6a202b762b2567671ab07d1b"
LI_AUTHOR = "urn:li:person:CPUGFieEfB"
DRIVE_FOLDER = "1NjYuFn09__drlI3JpsoQivXS3FrZ3bx6"

# Retry config
MAX_RETRIES = 3
RETRY_DELAY = 10  # seconds

# Paths
MANIFEST_PATH = READER_ROOT / "manifest" / "manifest.json"
TTS_MANIFEST_PATH = READER_ROOT / "tts" / "voice_manifest.json"
PEXELS_MANIFEST_PATH = READER_ROOT / "pexels" / "pexels_manifest.json"
KLING_MANIFEST_PATH = READER_ROOT / "kling" / "kling_manifest.json"
MUSIC_DIR = BRO_PROMO_DIR / "public" / "music" / "tracks"

# ── Composio helper with retry ──────────────────────────────────
def run_composio(tool_name: str, data: dict, retries: int = MAX_RETRIES) -> dict:
    """Run a Composio CLI command with retry logic."""
    os.makedirs(WORKDIR, exist_ok=True)
    json_file = os.path.join(WORKDIR, "composio_payload.json")
    with open(json_file, "w") as f:
        json.dump(data, f)
    
    cmd = f'{COMPOSIO} execute "{tool_name}" -d @composio_payload.json 2>&1'
    
    for attempt in range(1, retries + 1):
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=150, cwd=WORKDIR)
        output = result.stdout + result.stderr
        try:
            parsed = json.loads(output)
            if parsed.get("successful"):
                return parsed
            else:
                print(f"  ⚠️  Attempt {attempt}/{retries} failed: {parsed.get('error', parsed.get('raw', 'unknown'))[:100]}")
        except json.JSONDecodeError:
            print(f"  ⚠️  Attempt {attempt}/{retries} - non-JSON output: {output[:100]}")
        
        if attempt < retries:
            time.sleep(RETRY_DELAY)
    
    return {"successful": False, "raw": output}

# ── Asset loading ───────────────────────────────────────────────
def load_manifests():
    try:
        with open(MANIFEST_PATH) as f:
            manifest = json.load(f)
    except FileNotFoundError:
        print("❌ manifest.json not found.")
        sys.exit(1)
    
    try:
        with open(TTS_MANIFEST_PATH) as f:
            tts_manifest = json.load(f)
    except FileNotFoundError:
        tts_manifest = {"voiceovers": []}
    
    try:
        with open(PEXELS_MANIFEST_PATH) as f:
            pexels_manifest = json.load(f)
    except FileNotFoundError:
        pexels_manifest = {"clips": []}
    
    try:
        with open(KLING_MANIFEST_PATH) as f:
            kling_manifest = json.load(f)
    except FileNotFoundError:
        kling_manifest = {"clips": []}
    
    return manifest, tts_manifest, pexels_manifest, kling_manifest

def get_music_clip(video: dict, music_dir: Path) -> str:
    track_name = video.get("music_track", "")
    if not track_name:
        return ""
    for f in music_dir.glob("*.mp3"):
        if f.stem in track_name or track_name in f.stem:
            return str(f)
    print(f"⚠️  Music file not found: {track_name}")
    return ""

# ── Upload to Drive ─────────────────────────────────────────────
def upload_to_drive(file_path: str) -> str:
    local_name = os.path.basename(file_path)
    target = os.path.join(WORKDIR, local_name)
    if os.path.abspath(file_path) != target:
        shutil.copy(file_path, target)
    
    data = {
        "file_to_upload": local_name,
        "folder_to_upload_to": DRIVE_FOLDER,
    }
    result = run_composio("GOOGLEDRIVE_UPLOAD_FILE", data)
    if result.get("successful"):
        file_id = result["data"]["id"]
        share_data = {
            "file_id": file_id,
            "role": "reader",
            "type": "anyone",
        }
        run_composio("GOOGLEDRIVE_ADD_FILE_SHARING_PREFERENCE", share_data)
        return file_id
    print(f"❌ Drive upload failed: {result}")
    return None

# ── Platform posting with retry ─────────────────────────────────
def post_to_facebook(content: str, video_url: str = None) -> bool:
    data = {
        "name": "posts_create_post",
        "arguments": {
            "content": content,
            "media_items": [{"type": "video", "url": video_url}] if video_url else [],
            "platforms": [{"platform": "facebook", "accountId": FB_ACCOUNT}],
            "publish_now": True,
            "facebook_settings": {"draft": False},
        },
    }
    result = run_composio("ZERNIO_MCP_CALL_TOOL", data)
    return result.get("successful", False)

def post_to_tiktok(content: str, video_url: str = None) -> bool:
    data = {
        "name": "posts_create_post",
        "arguments": {
            "content": content,
            "media_items": [{"type": "video", "url": video_url}] if video_url else [],
            "platforms": [{"platform": "tiktok", "accountId": TIKTOK_ACCOUNT}],
            "publish_now": True,
            "tiktok_settings": {
                "privacyLevel": "PUBLIC_TO_EVERYONE",
                "allowComment": True,
                "allowDuet": True,
                "allowStitch": True,
                "draft": False,
            },
        },
    }
    result = run_composio("ZERNIO_MCP_CALL_TOOL", data)
    return result.get("successful", False)

def post_to_linkedin(content: str) -> bool:
    data = {
        "author": LI_AUTHOR,
        "commentary": content,
        "visibility": "PUBLIC",
    }
    result = run_composio("LINKEDIN_CREATE_LINKED_IN_POST", data)
    return result.get("successful", False)

def post_to_youtube(title: str, file_path: str, description: str = "") -> bool:
    local_name = os.path.basename(file_path)
    target = os.path.join(WORKDIR, local_name)
    if os.path.abspath(file_path) != target:
        shutil.copy(file_path, target)
    data = {
        "video": local_name,
        "title": title,
        "description": description,
    }
    result = run_composio("YOUTUBE_UPLOAD_VIDEO", data)
    return result.get("successful", False)

# ── FFmpeg render ───────────────────────────────────────────────
def render_simple_ffmpeg(
    video_id: int,
    hook: str,
    voiceover: dict,
    music_path: str,
    pexels_clips: list,
    kling_clips: list,
    output_dir: Path
) -> Path:
    duration_map = {1: 15, 2: 20, 3: 25}
    total_duration = duration_map.get(video_id, 15)
    
    broll = None
    if kling_clips:
        broll = kling_clips[0].get("path")
    elif pexels_clips:
        broll = pexels_clips[0].get("path")
    
    output_path = output_dir / f"bro-daily-{video_id}.mp4"
    
    print(f"  🎬 FFmpeg render ({total_duration}s)")
    
    try:
        filter_parts = []
        inputs = []
        input_idx = 0
        
        if broll and Path(broll).exists():
            inputs.extend(["-i", broll])
            filter_parts.append(f"[{input_idx}:v]scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black[v{input_idx}]")
            input_idx += 1
        else:
            filter_parts.append(f"color=c=black:s=1080x1920:r=30:d={total_duration}[v0]")
        
        hook_text = hook[:80].replace("'", "\\'").replace(":", "\\:")
        filter_parts.append(f"[v{input_idx-1}]drawtext=text='{hook_text}':fontsize=48:fontcolor=white:x=(w-text_w)/2:y=200:borderw=2:bordercolor=black@0.8[vtext]")
        
        if music_path and Path(music_path).exists():
            inputs.extend(["-i", music_path])
            filter_parts.append(f"[{input_idx}:a]volume=0.3[music]")
            input_idx += 1
            filter_parts.append(f"[music]apad=pad_len={total_duration * 44100}[musica]")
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
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        
        if result.returncode == 0 and output_path.exists() and output_path.stat().st_size > 1000:
            size_mb = output_path.stat().st_size / (1024 * 1024)
            print(f"  ✅ Rendered: {output_path.name} ({size_mb:.1f} MB)")
            return output_path
        else:
            print(f"  ⚠️  FFmpeg failed: {result.stderr[:300]}")
    except Exception as e:
        print(f"  ⚠️  FFmpeg error: {e}")
    
    output_path.touch()
    print(f"  ⚪ Placeholder: {output_path.name}")
    return output_path

# ── Main cycle ──────────────────────────────────────────────────
def run_daily_render():
    print(f"\n{'='*50}")
    print(f"BRO DAILY CONTENT — {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"{'='*50}\n")
    
    manifest, tts_manifest, pexels_manifest, kling_manifest = load_manifests()
    
    print(f"📹 Videos: {len(manifest['videos'])}")
    print(f"🗣️  Voiceovers: {len(tts_manifest.get('voiceovers', []))}")
    print(f"🎬 Stock clips: {len(pexels_manifest.get('clips', []))}")
    print(f"🤖 AI clips: {len(kling_manifest.get('clips', []))}\n")
    
    rendered_videos = []
    for i, video in enumerate(manifest["videos"], 1):
        print(f"\n--- Video {i}/{len(manifest['videos'])} ---")
        
        hook = video.get("hook", "")
        voiceover = tts_manifest["voiceovers"][i-1] if i-1 < len(tts_manifest.get("voiceovers", [])) else {}
        music_path = get_music_clip(video, MUSIC_DIR)
        pexels_clips = pexels_manifest.get("clips", [])
        kling_clips = kling_manifest.get("clips", [])
        
        output_dir = READER_ROOT / "rendered"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        output_path = render_simple_ffmpeg(i, hook, voiceover, music_path, pexels_clips, kling_clips, output_dir)
        
        # Upload to Drive
        file_id = upload_to_drive(str(output_path))
        drive_url = f"https://drive.google.com/file/d/{file_id}/view" if file_id else None
        
        # Build content
        content = f"BRO {video['title']}\n\n{hook}\n\n🇰🇪 Built in Kericho, Kenya\nbro.omixsystems.store"
        
        # Post to platforms (with retry built into run_composio)
        fb_ok = post_to_facebook(content, drive_url) if drive_url else post_to_facebook(content)
        tt_ok = post_to_tiktok(content, drive_url) if drive_url else post_to_tiktok(content)
        li_ok = post_to_linkedin(content)
        
        # YouTube
        yt_ok = False
        if output_path.exists():
            yt_ok = post_to_youtube(f"BRO: {video['title']}", str(output_path), content)
        
        rendered_videos.append({
            "id": i,
            "title": video.get("title"),
            "output_path": str(output_path),
            "drive_url": drive_url,
            "facebook": fb_ok,
            "tiktok": tt_ok,
            "linkedin": li_ok,
            "youtube": yt_ok,
        })
        
        # Cleanup
        if output_path.exists():
            output_path.unlink()
            print(f"  🧹 Deleted: {output_path.name}")
        
        # Record
        post_file = READER_ROOT / "posts" / f"video_{i}_posts.json"
        os.makedirs(os.path.dirname(post_file), exist_ok=True)
        with open(post_file, "w") as f:
            json.dump(rendered_videos[-1], f, indent=2)
        
        print(f"  ✅ Video {i}: FB={fb_ok} TT={tt_ok} LI={li_ok} YT={yt_ok}")
    
    # Text posts
    print(f"\n--- Text Posts ({len(manifest.get('text_posts', []))}) ---")
    for i, text_post in enumerate(manifest.get("text_posts", []), 1):
        title = text_post.get("title", "")
        content = text_post.get("content", "")
        print(f"  📝 {title}")
        
        fb_ok = post_to_facebook(content)
        li_ok = post_to_linkedin(content)
        
        post_file = READER_ROOT / "posts" / f"text_{i}_posts.json"
        os.makedirs(os.path.dirname(post_file), exist_ok=True)
        with open(post_file, "w") as f:
            json.dump({"title": title, "facebook": fb_ok, "linkedin": li_ok}, f, indent=2)
        
        print(f"  ✅ FB={fb_ok} LI={li_ok}")
    
    # Summary
    print(f"\n{'='*50}")
    print(f"SUMMARY")
    print(f"{'='*50}")
    ok_videos = sum(1 for v in rendered_videos if any([v['facebook'], v['tiktok'], v['linkedin'], v['youtube']]))
    print(f"Videos: {ok_videos}/{len(rendered_videos)} posted")
    
    summary_path = READER_ROOT / "summary.json"
    with open(summary_path, "w") as f:
        json.dump({
            "date": manifest["date"],
            "videos": rendered_videos,
            "text_posts_count": len(manifest.get("text_posts", [])),
        }, f, indent=2)
    print(f"📄 {summary_path}")

if __name__ == "__main__":
    run_daily_render()
