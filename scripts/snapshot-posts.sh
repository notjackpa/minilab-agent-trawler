#!/bin/bash
# snapshot-posts.sh — Open each URL, snapshot to temp file
# Usage: ./snapshot-posts.sh <urls_file> <output_dir> [delay_ms]
#
# urls_file: text file with one URL per line
# output_dir: directory for snapshot files (created if needed)
# delay_ms: delay in ms after opening each URL (default: 2000)

set -euo pipefail

URLS_FILE="$1"
OUTPUT_DIR="$2"
DELAY_MS="${3:-2000}"

mkdir -p "$OUTPUT_DIR"

TOTAL=$(wc -l < "$URLS_FILE" | tr -d ' ')
SUCCESS=0
FAIL=0

echo "📸 Snapshotting $TOTAL posts to $OUTPUT_DIR"

while IFS= read -r url; do
  # Skip empty lines
  [[ -z "$url" ]] && continue
  
  # Extract post ID from URL: /@user/post/POSTID
  POST_ID=$(echo "$url" | sed -n 's|.*/post/\([a-zA-Z0-9_-]*\).*|\1|p')
  if [[ -z "$POST_ID" ]]; then
    echo "  ⚠️  Could not extract post ID from: $url"
    FAIL=$((FAIL + 1))
    continue
  fi
  
  OUTPUT_FILE="$OUTPUT_DIR/${POST_ID}.txt"
  
  # Skip if already exists
  if [[ -f "$OUTPUT_FILE" ]]; then
    echo "  ⏭️  Already exists: $POST_ID"
    SUCCESS=$((SUCCESS + 1))
    continue
  fi
  
  # Open URL in new tab
  echo -n "  📖 $POST_ID ... "
  openclaw browser open "$url" > /dev/null 2>&1
  
  # Wait for page load
  sleep $(echo "$DELAY_MS / 1000" | bc)
  
  # Snapshot (ai format - default)
  SNAPSHOT=$(openclaw browser snapshot 2>&1)
  
  # Save to file
  echo "$SNAPSHOT" > "$OUTPUT_FILE"
  
  # Check if snapshot has content (not just login page)
  if echo "$SNAPSHOT" | grep -q "Login\|Sign in\|log in"; then
    echo "❌ Auth issue"
    FAIL=$((FAIL + 1))
  else
    echo "✅ Saved ($POST_ID)"
    SUCCESS=$((SUCCESS + 1))
  fi
  
  # Close tab
  openclaw browser close > /dev/null 2>&1 || true
  
done < "$URLS_FILE"

echo ""
echo "📊 Results: $SUCCESS success, $FAIL failed out of $TOTAL"
