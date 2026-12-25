#!/bin/bash
set -e
cd "$(dirname "$0")"
echo "=== Pushing MarketMind AI v2 to GitHub ==="
if [ ! -d ".git" ]; then
  git init
  git branch -M main
  git remote add origin https://github.com/prnbprusty123-tech/MarketMind-AI.git
fi
git add .
git commit -m "Deploy MarketMind AI v2: All NSE/BSE equities, 12-AI Council & Self-Adapting Engine" || echo "Nothing new to commit."
git push -u origin main
echo "=== DONE! Verify at: https://github.com/prnbprusty123-tech/MarketMind-AI ==="
