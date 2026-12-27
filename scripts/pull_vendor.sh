#!/usr/bin/env bash
# Re-pull vendored third-party repos (gitignored — not committed).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p vendor
cd vendor

repos=(
  "zhouxiaoka/autoclip"
  "SegFault42/HeliosGen"
  "facebookresearch/tribev2"
  "rdroste/unisal"
  "social-media-skills/instagram-carousel-skill"
  "AlGhozaliRamadhan/UnTikTok-Api"
  "gitroomhq/postiz-app"
)

for repo in "${repos[@]}"; do
  name=$(basename "$repo")
  if [ -d "$name/.git" ]; then
    echo "updating $name…"
    (cd "$name" && git pull --ff-only --depth 1)
  else
    echo "cloning $name…"
    git clone --depth 1 "https://github.com/$repo.git" "$name"
  fi
done

echo "done. Remotion is pulled as an npm dependency: cd renderer && npm install"
