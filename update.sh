#!/usr/bin/env bash
# Regenerate the complete Uncommon Knowledge feed from the official Podbean feed +
# Podbean's archive pages, and push it if anything changed. Run weekly (cron /
# systemd timer) to keep the feed current. Safe to run any time; it only commits
# when the XML actually changes.
set -euo pipefail
cd "$(dirname "$0")"

python3 gen_uk_feed.py uncommon-knowledge-complete.xml

if git diff --quiet -- uncommon-knowledge-complete.xml; then
  echo "No change -- feed already up to date."
else
  git add uncommon-knowledge-complete.xml
  git commit -q -m "Update feed ($(date -u +%Y-%m-%d))"
  git push -q origin main
  echo "Pushed updated feed. Live within ~5 min at:"
  echo "  https://raw.githubusercontent.com/gbr476/uncommon-knowledge-feed/main/uncommon-knowledge-complete.xml"
fi
