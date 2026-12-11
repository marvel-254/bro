#!/bin/bash
# Project Helios — Daily Content Pipeline (08:00 EAT)
export PATH=$PATH:/home/marvel/.local/bin
export HOME=/home/marvel
cd /home/marvel/helios

echo "=== $(date '+%Y-%m-%d %H:%M:%S') Helios Daily Run ===" >> /home/marvel/helios/daily_pipeline.log

# 1. Plan content
python3 content_pipeline/scripts/content_planner.py >> /home/marvel/helios/daily_pipeline.log 2>&1

# 2. Fetch stock clips
python3 content_pipeline/scripts/pexels_fetcher.py 3 >> /home/marvel/helios/daily_pipeline.log 2>&1

# 3. Generate voiceovers
python3 content_pipeline/scripts/edge_tts_voice.py >> /home/marvel/helios/daily_pipeline.log 2>&1

# 4. Render + post (composio integration)
python3 content_pipeline/local_renderer.py >> /home/marvel/helios/daily_pipeline.log 2>&1

echo "=== Run complete ===" >> /home/marvel/helios/daily_pipeline.log
