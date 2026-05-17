#!/usr/bin/env python3
"""
extract-snapshots.py — Parse snapshot files and extract post data

Usage:
  python3 extract-snapshots.py --dir <snapshot_dir> --keyword <keyword> --output <jsonl_path>

Reads all .txt files in snapshot_dir, extracts:
  - content, views, likes, replies, reposts, postDateTime, url

Writes JSONL output.
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone


def parse_relative_timestamp(text):
    """Parse relative timestamp from snapshot text and return ISO datetime string.
    
    Handles formats found in Threads snapshots:
    - '1h', '2h', '14m', '45m' (hours/minutes)
    - '1d', '3d', '7d' (days)
    - '1w', '2w' (weeks)
    - 'about an hour ago', '14 minutes ago', '2 days ago'
    - 'May 11, 2026' (absolute date)
    
    Returns ISO 8601 string in UTC, or None if unparseable.
    """
    if not text:
        return None
    
    text = text.strip()
    now_utc = datetime.now(timezone.utc)
    
    # Short forms: 1h, 14m, 3d, 2w
    m = re.match(r'^(\d+)([hmdw])$', text)
    if m:
        val = int(m.group(1))
        unit = m.group(2)
        if unit == 'h':
            delta = timedelta(hours=val)
        elif unit == 'm':
            delta = timedelta(minutes=val)
        elif unit == 'd':
            delta = timedelta(days=val)
        elif unit == 'w':
            delta = timedelta(weeks=val)
        else:
            return None
        return (now_utc - delta).isoformat()
    
    # Human readable: "14 minutes ago", "about an hour ago", "2 days ago"
    m = re.match(r'^(?:about\s+)?(?:an?\s+)?(\d+)\s*(minute|min|hour|hr|day|week|month|year)s?\s+ago$', text, re.IGNORECASE)
    if m:
        val = int(m.group(1))
        unit = m.group(2).lower()
        if unit in ('minute', 'min'):
            delta = timedelta(minutes=val)
        elif unit in ('hour', 'hr'):
            delta = timedelta(hours=val)
        elif unit == 'day':
            delta = timedelta(days=val)
        elif unit == 'week':
            delta = timedelta(weeks=val)
        elif unit == 'month':
            delta = timedelta(days=val * 30)
        elif unit == 'year':
            delta = timedelta(days=val * 365)
        else:
            return None
        return (now_utc - delta).isoformat()
    
    # "an hour ago", "a day ago"
    m = re.match(r'^(?:about\s+)?(?:an?\s+)(hour|day|minute|week)\s+ago$', text, re.IGNORECASE)
    if m:
        unit = m.group(1).lower()
        if unit == 'hour':
            delta = timedelta(hours=1)
        elif unit == 'day':
            delta = timedelta(days=1)
        elif unit == 'minute':
            delta = timedelta(minutes=1)
        elif unit == 'week':
            delta = timedelta(weeks=1)
        else:
            return None
        return (now_utc - delta).isoformat()
    
    # Absolute date: "May 11, 2026"
    m = re.match(r'^(\w+\s+\d{1,2},?\s+\d{4})$', text)
    if m:
        try:
            dt = datetime.strptime(m.group(1).replace(',', ''), '%B %d %Y')
            dt = dt.replace(tzinfo=timezone.utc)
            return dt.isoformat()
        except ValueError:
            pass
    
    return None


def extract_post_data(file_path, post_id):
    """Extract post data from a snapshot file."""
    with open(file_path, "r") as f:
        raw = f.read()
    
    result = {
        "content": "",
        "url": f"https://www.threads.com/@unknown/post/{post_id}",
        "postDateTime": None,
        "likes": 0,
        "replies": 0,
        "reposts": 0,
        "views": None,
        "is_reply": False,
    }
    
    # ── Step 1: Check if this is a reply post ──
    # Reply posts contain "Replying to" text followed by a username
    # Structure:
    #   - text: Replying to
    #   - generic: "@username"
    if "text: Replying to" in raw or '- text: Replying to' in raw:
        result["is_reply"] = True
        return result  # Skip reply posts entirely
    
    # ── Step 2: Extract username from snapshot ──
    # Look for the post URL line that contains the username:
    #   - /url: /@username/post/POSTID
    # This appears near the timestamp link
    url_match = re.search(r'/url:\s*/@([\w.]+)/post/' + re.escape(post_id), raw)
    if url_match:
        username = url_match.group(1)
        result["url"] = f"https://www.threads.com/@{username}/post/{post_id}"
    
    # ── Step 2b: Extract post timestamp ──
    # Find the time element associated with this post's URL.
    # The URL appears TWICE in the snapshot: once in the header (no time),
    # once in the post body (with time element right after).
    # We need to find the body occurrence.
    #
    # Structure in snapshot:
    #   link "about an hour ago" [ref=xxx]:
    #     - /url: /@username/post/POSTID
    #     - time [ref=xxx]:
    #       - generic "about an hour ago" [ref=xxx]: 1h
    lines = raw.split("\n")
    target_url_line = None
    for i, line in enumerate(lines):
        if f'/post/{post_id}' in line and '/url:' in line:
            # Look forward 1-4 lines for the time element
            found_time = False
            for j in range(i + 1, min(i + 5, len(lines))):
                time_line = lines[j]
                if '- time [' in time_line:
                    # Next line should have the generic with timestamp
                    for k in range(j + 1, min(j + 3, len(lines))):
                        ts_match = re.search(r'- generic ".+?" \[ref=\w+\]:\s*(.+)$', lines[k])
                        if ts_match:
                            ts_text = ts_match.group(1).strip()
                            result["postDateTime"] = parse_relative_timestamp(ts_text)
                            found_time = True
                            break
                    break
            if found_time:
                target_url_line = i  # anchor for content extraction
                break  # Found the body occurrence, stop searching
    
    # ── Step 3: Extract engagement metrics ──
    
    # Extract views
    views_match = re.search(r'([\d.]+[KMB]?)\s*views', raw, re.IGNORECASE)
    if views_match:
        result["views"] = parse_number(views_match.group(1))
    
    # Extract likes — first Like button with a number = main post
    likes_match = re.search(r'button "Like (\d+)"', raw)
    if likes_match:
        result["likes"] = int(likes_match.group(1))
    
    # Extract replies
    replies_match = re.search(r'button "Reply (\d+)"', raw)
    if replies_match:
        result["replies"] = int(replies_match.group(1))
    
    # Extract reposts
    reposts_match = re.search(r'button "Repost (\d+)"', raw)
    if reposts_match:
        result["reposts"] = int(reposts_match.group(1))
    
    # ── Step 4: Extract main post content ──
    #
    # Strategy: Find the "More" button that appears after the timestamp,
    # then collect all text from generic elements and text: lines
    # until we hit the first "Like N" button (with a number).
    #
    # Structure:
    #   - link "X hours ago" (with post URL)
    #   - time [ref=xxx]:
    #     - generic "X hours ago" [ref=xxx]: Xh
    #   - button "Edited" (optional)
    #   - button "More"
    #   - generic [ref=xxx]: post paragraph 1
    #   - generic [ref=xxx]:
    #     - text: post paragraph 2
    #   - button "Like N"
    
    post_text_parts = []

    # Find the start index: the "More" button after the TARGET post's timestamp.
    # anchor from target_url_line so we skip any parent post that appears above.
    start_idx = None
    if target_url_line is not None:
        for i in range(target_url_line, min(target_url_line + 20, len(lines))):
            if '- button "More"' in lines[i]:
                start_idx = i
                break

    if start_idx is None:
        # Fallback: first "More" button near any time element
        for i, line in enumerate(lines):
            if '- button "More" [ref=' in line:
                for j in range(max(0, i - 5), i):
                    if 'time [' in lines[j] or ('generic "' in lines[j] and 'hours ago' in lines[j]):
                        start_idx = i
                        break
                if start_idx:
                    break

    if start_idx is None:
        # Last resort: first "More" button after the post URL
        for i, line in enumerate(lines):
            if f'/post/{post_id}' in line:
                for j in range(i, min(i + 20, len(lines))):
                    if '- button "More"' in lines[j]:
                        start_idx = j
                        break
                break
    
    if start_idx is None:
        return result
    
    # Find the end index: first "Like N" button (with number)
    end_idx = None
    for i in range(start_idx, len(lines)):
        if re.search(r'button "Like \d+', lines[i]):
            end_idx = i
            break
    
    if end_idx is None:
        # Fallback: first unnumbered Like button
        for i in range(start_idx, len(lines)):
            if re.search(r'button "Like"', lines[i]):
                end_idx = i
                break
    
    if end_idx is None:
        return result
    
    # Collect text content between start and end
    skip_texts = {"View activity", "Translate", "Teruskan membaca", "Thread"}
    
    for i in range(start_idx, end_idx):
        line = lines[i]
        stripped = line.strip()
        
        if not stripped:
            continue
        
        # Skip URL lines
        if stripped.startswith("/url:"):
            continue
        
        # Skip pure UI elements (img, button, link, /url, time)
        if re.match(r'^- (img|button|link|/url|time)', stripped):
            continue
        
        # Skip time display generics (e.g., "4h", "12h")
        if re.match(r'^\s*- generic "\d+h"', stripped):
            continue
        
        # Skip "Replying to" text and the following username generic
        if "Replying to" in stripped:
            continue
        
        # Extract text from "text:" lines
        text_match = re.match(r'- text:\s*(.+)', stripped)
        if text_match:
            text = text_match.group(1).strip()
            if text and text not in skip_texts:
                post_text_parts.extend(split_inline_bullets(text))
            continue
        
        # Extract text from "generic [ref=xxx]: content" lines
        generic_match = re.match(r'^\s*- generic \[ref=\w+\]:\s+(.+)$', stripped)
        if generic_match:
            text = generic_match.group(1).strip()
            # Strip outer quotes if present (snapshot wraps some strings in "...")
            if len(text) >= 2 and text[0] == '"' and text[-1] == '"':
                text = text[1:-1].strip()
            if text and not text.startswith("http") and text not in skip_texts:
                # Skip view counts
                if re.match(r'^\d+\.?\d*[KMB]?\s*views?$', text, re.IGNORECASE):
                    continue
                # Skip short time-only generics
                if re.match(r'^\d+h$', text):
                    continue
                # Skip page counter fragments ("2", "10", "/")
                if re.match(r'^\d+$', text) or text == '/':
                    continue
                post_text_parts.extend(split_inline_bullets(text))
            continue
    
    # Clean up: remove duplicates and very short fragments
    cleaned = []
    seen = set()
    for part in post_text_parts:
        if part and part not in seen and len(part) > 2:
            cleaned.append(part)
            seen.add(part)
    
    result["content"] = "\n".join(cleaned)
    
    return result


def split_inline_bullets(text):
    """Split concatenated bullets like 'intro * item1 * item2' or '• a • b • c' into separate lines."""
    if re.search(r'\s+[•*]', text):
        parts = re.split(r'\s+(?=[•*])', text)
        return [p.strip() for p in parts if p.strip()]
    return [text]


def parse_number(s):
    """Parse a number string like '1.2K', '1,234', '123' to integer."""
    s = s.strip()
    if s.upper().endswith("K"):
        return int(float(s[:-1]) * 1000)
    if s.upper().endswith("M"):
        return int(float(s[:-1]) * 1000000)
    return int(s.replace(",", "").replace(".", ""))


def main():
    parser = argparse.ArgumentParser(description="Extract post data from snapshot files")
    parser.add_argument("--dir", required=True, help="Directory containing snapshot .txt files")
    parser.add_argument("--keyword", required=True, help="Keyword tag for posts")
    parser.add_argument("--output", required=True, help="Output JSONL file path")
    args = parser.parse_args()
    
    # Find all snapshot files
    snapshot_files = sorted([
        f for f in os.listdir(args.dir) 
        if f.endswith(".txt") and not f.startswith(".")
    ])
    
    print(f"📂 Found {len(snapshot_files)} snapshot files in {args.dir}")
    
    posts = []
    reply_count = 0
    for filename in snapshot_files:
        post_id = filename[:-4]  # Remove .txt
        file_path = os.path.join(args.dir, filename)
        
        try:
            post = extract_post_data(file_path, post_id)
            
            # Skip reply posts
            if post.get("is_reply"):
                reply_count += 1
                print(f"  ⏭️ {post_id}: SKIPPED (reply post)")
                continue
            
            posts.append(post)
            content_preview = post["content"][:60].replace("\n", " ") if post["content"] else "(empty)"
            print(f"  ✅ {post_id}: views={post['views']}, content='{content_preview}...'")
        except Exception as e:
            print(f"  ❌ {post_id}: {e}")
    
    # Write JSONL
    with open(args.output, "w") as f:
        for post in posts:
            f.write(json.dumps(post, ensure_ascii=False) + "\n")
    
    print(f"\n📝 Wrote {len(posts)} posts to {args.output}")
    if reply_count:
        print(f"⏭️ Skipped {reply_count} reply posts")
    print(f"📊 Views coverage: {sum(1 for p in posts if p['views'] is not None)}/{len(posts)}")
    print(f"📊 Content coverage: {sum(1 for p in posts if p['content'])}/{len(posts)}")


if __name__ == "__main__":
    main()
