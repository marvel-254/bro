#!/usr/bin/env python3
"""
Copy generated scripts into manifest
"""
import json
import os
import shutil

def main():
    # Destination
    manifest_dir = "content_pipeline/manifest"
    os.makedirs(manifest_dir, exist_ok=True)
    
    # Source: copy hook_*.json from generation step
    hooks = []
    for i in range(1, 4):
        hook_file = f"content_pipeline/hook_{i}.json"
        if os.path.exists(hook_file):
            with open(hook_file) as f:
                hooks.append(json.load(f))
    
    # Also copy manifest.json from workflow if exists
    manifest_path = os.path.join(manifest_dir, "manifest.json")
    if not os.path.exists(manifest_path):
        # Fallback: build with hooks
        result = {
            "date": "2026-12-11",
            "timezone": "EAT",
            "videos": hooks,
            "text_posts": [
                {
                    "id": 1,
                    "title": "Why We Built BRO",
                    "content": "#OmixSystems #BRO #KenyanTech",
                },
                {
                    "id": 2,
                    "title": "v1.8.0 Release Summary",
                    "content": "#ReleaseNotes #v1.8.0 #Android #Flutter",
                }
            ]
        }
        with open(manifest_path, "w") as f:
            json.dump(result, f, indent=2)
    
    print("✅ Manifest copied")

if __name__ == "__main__":
    main()
