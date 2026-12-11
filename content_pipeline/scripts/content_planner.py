#!/usr/bin/env python3
"""
Daily Content Planner for BRO
Generates fresh video scripts + text posts using LLM (GitHub Models) or templates
"""
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

# Config
REPO_ROOT = Path("/home/marvel/bro-content")
MANIFEST_DIR = REPO_ROOT / "content_pipeline" / "manifest"
SCRIPTS_DIR = REPO_ROOT / "content_pipeline" / "scripts"
MANIFEST_DIR.mkdir(parents=True, exist_ok=True)
SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)

# Content themes for rotation
VIDEO_THEMES = [
    {
        "id": "feature-spotlight",
        "title": "New Feature Spotlight",
        "hook_templates": [
            "🚀 BRO just dropped a game-changing feature: {feature}",
            "💡 This BRO feature changes everything: {feature}",
            "🔥 Stop doing {old_way} — BRO now has {feature}",
        ],
        "cta": "Try it at bro.omixsystems.store",
    },
    {
        "id": "tech-stack",
        "title": "What Powers BRO",
        "hook_templates": [
            "⚡ BRO handles 100k+ messages with {tech}",
            "🛠️ Why BRO chose {tech} over {alt_tech}",
            "📊 The architecture behind BRO's speed: {tech}",
        ],
        "cta": "See the stack: github.com/marvel-254/bro",
    },
    {
        "id": "build-in-africa",
        "title": "Built In Kenya",
        "hook_templates": [
            "🇰🇪 Built in Kericho, Kenya — serving millions across Africa",
            "🌍 From Kericho to the world: BRO's African roots",
            "💪 Why we build BRO in Kenya (and why it matters)",
        ],
        "cta": "Join us: bro.omixsystems.store",
    },
]

TEXT_POST_THEMES = [
    {
        "id": "why-bro",
        "title": "Why We Built BRO",
        "angles": [
            "No bloat. No contracts. No locked features. Just fast, affordable, secure messaging.",
            "Messaging apps forgot about emerging markets. BRO didn't.",
            "Your data, your community, your rules. That's BRO.",
        ],
        "hashtags": ["#OmixSystems", "#BRO", "#KenyanTech", "#BuildInAfrica", "#Messaging"],
    },
    {
        "id": "v18-update",
        "title": "v1.8.0 Release Summary",
        "angles": [
            "50 issues closed. 17 major features. 7 database migrations. All tests passing. v1.8.0 is here.",
            "Explore hub + music mini-player. Light/Dark/System themes. RLS security. Swipe-to-reply. Missed calls tracking.",
            "From Kericho to the world: BRO v1.8.0 ships. Full changelog at github.com/marvel-254/chat-app/releases/tag/v1.8.0",
        ],
        "hashtags": ["#ReleaseNotes", "#v1.8.0", "#Android", "#Flutter", "#Supabase", "#OpenSource"],
    },
]

def get_llm_hooks():
    """Try to use GitHub Models (free in Actions) or local LLM for enhanced hooks."""
    try:
        # In GitHub Actions, use gh models
        # For local, check if ollama is running
        result = subprocess.run(
            ["which", "ollama"],
            capture_output=True, text=True
        )
        if result.returncode == 0:
            # Try local ollama
            prompt = """Generate 3 viral TikTok/Reels hooks for an AI messaging app called BRO built in Kenya.
Format: JSON array of hooks. Each hook: 15-20 words, starts with emoji, mentions Kenya/Kericho, has CTA."""
            try:
                result = subprocess.run(
                    ["ollama", "run", "llama3.2:3b", prompt],
                    capture_output=True, text=True, timeout=30
                )
                if result.returncode == 0:
                    # Try to extract JSON
                    import re
                    match = re.search(r'\[.*\]', result.stdout, re.DOTALL)
                    if match:
                        return json.loads(match.group())
            except Exception as e:
                print(f"Ollama attempt failed: {e}")
    except Exception as e:
        print(f"LLM not available: {e}")
    
    return None

def generate_daily_content(date_str: str = None) -> dict:
    """Generate fresh content plan for a given date."""
    if date_str is None:
        date_str = datetime.now().strftime("%Y-%m-%d")
    
    # Try LLM first
    llm_hooks = get_llm_hooks()
    
    # Select themes (rotate based on date for variety)
    day_num = int(datetime.strptime(date_str, "%Y-%m-%d").strftime("%j"))  # day of year
    
    selected_videos = []
    for i, theme in enumerate(VIDEO_THEMES):
        # Rotate hook template based on day
        hook_tmpl = theme["hook_templates"][day_num % len(theme["hook_templates"])]
        
        # Fill in placeholders with day-specific content
        features = [
            "swipe-to-reply", "music mini-player", "Light/Dark themes",
            "RLS security", "missed calls tracking", "download & share media",
            "text status styling", "RLS circles", "ABI-matched APK", "admin moderation"
        ]
        techs = ["React Native", "Flutter", "Supabase", "PostgreSQL", "TypeScript", "Redis"]
        
        filled_hook = hook_tmpl.format(
            feature=features[(day_num + i) % len(features)],
            old_way="manual replies" if "reply" in hook_tmpl else "basic messaging",
            tech=techs[(day_num + i) % len(techs)],
            alt_tech="Firebase" if "Supabase" in techs[(day_num + i) % len(techs)] else "alternatives"
        )
        
        video = {
            "id": i + 1,
            "theme_id": theme["id"],
            "title": theme["title"],
            "hook": filled_hook,
            "cta": theme["cta"],
            "duration_sec": 15 + (i * 5),  # 15, 20, 25s
            "music_track": [
                "upbeat-synth.mp3",
                "cinematic-build.mp3", 
                "deep-drone.mp3"
            ][i],
            "style": ["energetic", "educational", "inspirational"][i],
        }
        selected_videos.append(video)
    
    # If LLM provided hooks, use those instead
    if llm_hooks and len(llm_hooks) >= 3:
        for i, video in enumerate(selected_videos):
            video["hook"] = llm_hooks[i]
            video["llm_generated"] = True
    
    # Text posts
    text_posts = []
    for i, theme in enumerate(TEXT_POST_THEMES):
        angle = theme["angles"][day_num % len(theme["angles"])]
        post = {
            "id": i + 1,
            "theme_id": theme["id"],
            "title": theme["title"],
            "angle": angle,
            "content": angle + f"\n\nBuilt in Kericho, Kenya 🇰🇪\nbro.omixsystems.store",
            "hashtags": theme["hashtags"],
        }
        text_posts.append(post)
    
    # Build complete plan
    plan = {
        "date": date_str,
        "timezone": "EAT",
        "generated_at": datetime.now().isoformat(),
        "videos": selected_videos,
        "text_posts": text_posts,
    }
    
    return plan

def save_plan(plan: dict):
    """Save plan to manifest and scripts directories."""
    # Main manifest
    manifest_path = MANIFEST_DIR / "manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(plan, f, indent=2)
    
    # Individual hook files
    for video in plan["videos"]:
        hook_path = SCRIPTS_DIR / f"hook_{video['id']}.json"
        with open(hook_path, "w") as f:
            json.dump(video, f, indent=2)
    
    # Text posts
    posts_path = SCRIPTS_DIR / "text_posts.json"
    with open(posts_path, "w") as f:
        json.dump(plan["text_posts"], f, indent=2)
    
    print(f"✅ Plan saved to {manifest_path}")
    print(f"✅ Hooks saved to {SCRIPTS_DIR}/hook_*.json")
    print(f"✅ Text posts saved to {posts_path}")

def main():
    date_str = sys.argv[1] if len(sys.argv) > 1 else None
    plan = generate_daily_content(date_str)
    save_plan(plan)
    
    # Print summary
    print("\n=== DAILY CONTENT PLAN ===")
    print(f"Date: {plan['date']} (EAT)")
    print(f"\n📹 VIDEOS ({len(plan['videos'])}):")
    for v in plan["videos"]:
        print(f"  {v['id']}. {v['title']} ({v['duration_sec']}s)")
        print(f"     Hook: {v['hook'][:80]}...")
        print(f"     Music: {v['music_track']}")
    print(f"\n📝 TEXT POSTS ({len(plan['text_posts'])}):")
    for p in plan["text_posts"]:
        print(f"  {p['id']}. {p['title']}")
        print(f"     {p['angle'][:80]}...")

if __name__ == "__main__":
    main()
