#!/usr/bin/env python3
"""
parse-snapshots.py — Parse Threads browser snapshots into JSONL

Usage:
  python3 parse-snapshots.py --crawl-id <id> --keyword <keyword>
  
  or with direct file list:
  python3 parse-snapshots.py --files snapshot1.txt snapshot2.txt ...

Snapshots should be saved to /Users/jackpa/.openclaw/workspace/trawler/snapshots/<crawl-id>/
Each snapshot is the raw text output from the browser snapshot tool.
"""

import argparse
import json
import os
import re
import sys
import uuid
from datetime import datetime, timedelta, timezone


# Threads.com interaction metrics regex patterns
PATTERNS = {
    # Handles: @username
    "username": re.compile(r"@([a-zA-Z0-9_.]+)"),
    # Post URLs: /@username/post/POSTID
    "post_url": re.compile(r"(https://www\.threads\.net/@[a-zA-Z0-9_.]+/post/[a-zA-Z0-9_-]+)"),
    # Relative time indicators: "2h", "3d", "5m", "1w", "1y"
    "relative_time": re.compile(r"(\d+)([smhdwy])\b", re.IGNORECASE),
    # Metrics: numbers followed by labels like "likes", "replies", "reposts", "views"
    "likes": re.compile(r"(\d[\d,]*)\s*likes?"),
    "replies": re.compile(r"(\d[\d,]*)\s*repl(?:ies|y)"),
    "reposts": re.compile(r"(\d[\d,]*)\s*(?:reposts?|reposts?)"),
    "views": re.compile(r"(\d[\d,]*)\s*views?"),
}


def parse_wib_offset():
    """Return WIB timezone offset (+7 hours)."""
    return timezone(timedelta(hours=7))


def parse_relative_time(time_str, crawl_start=None):
    """Convert relative time string (e.g. '2h', '3d') to ISO 8601."""
    if crawl_start is None:
        crawl_start = datetime.now(wib())

    match = re.match(r"(\d+)([smhdwy])", time_str, re.IGNORECASE)
    if not match:
        return None

    value = int(match.group(1))
    unit = match.group(2).lower()

    if unit == "m":
        delta = timedelta(minutes=value)
    elif unit == "h":
        delta = timedelta(hours=value)
    elif unit == "d":
        delta = timedelta(days=value)
    elif unit == "w":
        delta = timedelta(weeks=value)
    elif unit == "y":
        delta = timedelta(days=value * 365)
    else:
        delta = timedelta(hours=value)

    result = crawl_start - delta
    return result.isoformat()


def wib():
    """Get WIB timezone."""
    return timezone(timedelta(hours=7))


def parse_snapshot_text(text, crawl_start=None):
    """
    Parse a single Threads browser snapshot text into a list of post dicts.
    
    The snapshot format from browser tool looks like:
    - Each post appears as a block with author, content, metrics, URL
    - We need to identify post boundaries and extract fields
    """
    posts = []
    
    # Split into lines and process
    lines = text.split("\n")
    
    current_post = None
    current_content = []
    in_post = False
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        # Detect a new post by looking for @username patterns
        # that look like author handles
        username_match = re.match(r"^@([a-zA-Z0-9_.]+)$", line)
        if username_match:
            # If we have a previous post, save it
            if current_post and current_post.get("content"):
                current_post["content"] = "\n".join(current_content).strip()
                posts.append(current_post)
            
            # Start a new post
            current_post = {
                "username": username_match.group(1),
                "url": None,
                "postDateTime": None,
                "likes": 0,
                "replies": 0,
                "reposts": 0,
                "views": None,
            }
            current_content = []
            in_post = True
            continue
        
        # Detect post URLs
        url_match = PATTERNS["post_url"].search(line)
        if url_match and current_post:
            current_post["url"] = url_match.group(1)
            continue
        
        # Detect relative time (e.g. "2h", "3d")
        time_match = PATTERNS["relative_time"].search(line)
        if time_match and current_post and not current_post.get("postDateTime"):
            current_post["postDateTime"] = parse_relative_time(
                time_match.group(0), crawl_start
            )
            continue
        
        # Detect metrics
        if current_post:
            likes_match = PATTERNS["likes"].search(line)
            if likes_match:
                current_post["likes"] = int(likes_match.group(1).replace(",", ""))
                continue
            
            replies_match = PATTERNS["replies"].search(line)
            if replies_match:
                current_post["replies"] = int(replies_match.group(1).replace(",", ""))
                continue
            
            reposts_match = PATTERNS["reposts"].search(line)
            if reposts_match:
                current_post["reposts"] = int(reposts_match.group(1).replace(",", ""))
                continue
            
            views_match = PATTERNS["views"].search(line)
            if views_match:
                current_post["views"] = int(views_match.group(1).replace(",", ""))
                continue
        
        # Everything else is content (if we're in a post)
        if in_post and current_post:
            # Skip lines that look like UI elements, not content
            skip_patterns = [
                r"^(Search|Trending|Following|Suggested)$",
                r"^(Follow|Like|Reply|Repost|Share|More)$",
                r"^(Threads|Instagram|Meta)$",
                r"^Verified$",
                r"^\d+\s*(followers|following)$",
            ]
            should_skip = any(re.match(p, line, re.IGNORECASE) for p in skip_patterns)
            
            if not should_skip:
                current_content.append(line)
    
    # Don't forget the last post
    if current_post and current_content:
        current_post["content"] = "\n".join(current_content).strip()
        posts.append(current_post)
    
    return posts


def parse_snapshot_ai_format(text, crawl_start=None):
    """
    Parse snapshots where posts are structured with clear AI-readable blocks.
    Handles the aria-ref format from browser snapshots.
    
    This is a more aggressive parser that looks for content blocks
    between known post delimiters.
    """
    posts = []
    
    # Try to find posts by looking for @username patterns
    # that appear as standalone author indicators
    sections = re.split(r"\n\s*@\w+", text)
    
    # First section might not have a username
    first_section = sections[0]
    first_username = re.search(r"@\w+", first_section)
    
    all_sections = []
    if first_username:
        all_sections.append(first_section)
    all_sections.extend(sections[1:])
    
    for section in all_sections:
        section = section.strip()
        if not section:
            continue
        
        # Extract username
        username_match = re.match(r"([a-zA-Z0-9_.]+)", section)
        username = username_match.group(1) if username_match else "unknown"
        
        # Extract URL
        url_match = re.search(
            r"(https://www\.threads\.net/@[a-zA-Z0-9_.]+/post/[a-zA-Z0-9_-]+)",
            section,
        )
        url = url_match.group(1) if url_match else None
        
        # Extract time
        time_match = re.search(r"(\d+[smhdwy])\b", section, re.IGNORECASE)
        post_datetime = (
            parse_relative_time(time_match.group(1), crawl_start) if time_match else None
        )
        
        # Extract metrics
        likes = 0
        replies = 0
        reposts = 0
        views = None
        
        likes_match = re.search(r"(\d[\d,]*)\s*likes?", section)
        if likes_match:
            likes = int(likes_match.group(1).replace(",", ""))
        
        replies_match = re.search(r"(\d[\d,]*)\s*repl(?:ies|y)", section)
        if replies_match:
            replies = int(replies_match.group(1).replace(",", ""))
        
        reposts_match = re.search(r"(\d[\d,]*)\s*reposts?", section)
        if reposts_match:
            reposts = int(reposts_match.group(1).replace(",", ""))
        
        views_match = re.search(r"(\d[\d,]*)\s*views?", section)
        if views_match:
            views = int(views_match.group(1).replace(",", ""))
        
        # Extract content: everything between username and metrics/URL
        # Remove username, URL, time, and metrics to get the content
        content = section
        
        # Remove patterns that are not content
        content = re.sub(r"https://www\.threads\.net/[^\s]+", "", content)
        content = re.sub(r"\d+[smhdwy]\b", "", content, flags=re.IGNORECASE)
        content = re.sub(r"\d[\d,]*\s*likes?", "", content)
        content = re.sub(r"\d[\d,]*\s*repl(?:ies|y)", "", content)
        content = re.sub(r"\d[\d,]*\s*reposts?", "", content)
        content = re.sub(r"\d[\d,]*\s*views?", "", content)
        content = re.sub(r"^([a-zA-Z0-9_.]+)\s*", "", content)
        
        # Clean up
        content = re.sub(r"\n{3,}", "\n\n", content)  # Remove excess newlines
        content = content.strip()
        
        # Skip empty or very short content (likely UI elements)
        if len(content) < 10:
            continue
        
        posts.append({
            "content": content,
            "url": url,
            "postDateTime": post_datetime,
            "likes": likes,
            "replies": replies,
            "reposts": reposts,
            "views": views,
        })
    
    return posts


def main():
    parser = argparse.ArgumentParser(description="Parse Threads snapshots into JSONL")
    parser.add_argument(
        "--crawl-id",
        help="Crawl ID (snapshots in snapshots/<crawl-id>/)",
    )
    parser.add_argument("--keyword", help="Keyword used for crawl")
    parser.add_argument(
        "--files", nargs="+", help="Direct list of snapshot files to parse"
    )
    parser.add_argument(
        "--snapshots-dir",
        default="/Users/jackpa/.openclaw/workspace/trawler/snapshots",
        help="Base snapshots directory",
    )
    parser.add_argument(
        "--output-dir",
        default="/Users/jackpa/.openclaw/workspace/trawler/output",
        help="Output directory for JSONL files",
    )
    args = parser.parse_args()
    
    crawl_start = datetime.now(wib())
    
    # Determine snapshot files
    snapshot_files = []
    if args.crawl_id:
        crawl_dir = os.path.join(args.snapshots_dir, args.crawl_id)
        if not os.path.exists(crawl_dir):
            print(f"Error: Crawl directory not found: {crawl_dir}", file=sys.stderr)
            sys.exit(1)
        snapshot_files = sorted(
            [os.path.join(crawl_dir, f) for f in os.listdir(crawl_dir) if f.endswith(".txt")]
        )
        if not snapshot_files:
            print(f"Error: No snapshot files found in {crawl_dir}", file=sys.stderr)
            sys.exit(1)
    elif args.files:
        snapshot_files = args.files
    else:
        print("Error: Provide --crawl-id or --files", file=sys.stderr)
        sys.exit(1)
    
    print(f"📂 Parsing {len(snapshot_files)} snapshot file(s)...")
    
    # Parse all snapshots
    all_posts = []
    seen_urls = set()
    
    for filepath in snapshot_files:
        print(f"  📄 {os.path.basename(filepath)}")
        with open(filepath, "r") as f:
            text = f.read()
        
        # Try the AI format parser first (handles browser tool output better)
        posts = parse_snapshot_ai_format(text, crawl_start)
        
        if not posts:
            # Fallback to the simpler parser
            posts = parse_snapshot_text(text, crawl_start)
        
        print(f"     → {len(posts)} posts extracted")
        
        # Deduplicate by URL
        for post in posts:
            if post.get("url") and post["url"] not in seen_urls:
                seen_urls.add(post["url"])
                all_posts.append(post)
    
    print(f"\n📊 Total unique posts: {len(all_posts)}")
    
    # Write JSONL
    os.makedirs(args.output_dir, exist_ok=True)
    timestamp = crawl_start.strftime("%Y%m%d%H%M")
    crawl_uuid = str(uuid.uuid4())
    keyword_part = args.keyword or "crawl"
    # Sanitize keyword for filename
    keyword_safe = re.sub(r"[^a-zA-Z0-9_-]", "", keyword_part.lower())[:30]
    
    outpath = os.path.join(args.output_dir, f"{timestamp}-{crawl_uuid}.jsonl")
    
    with open(outpath, "w") as f:
        for post in all_posts:
            # Ensure views is null (None) if not set
            if post.get("views") is None or post.get("views") == "":
                post["views"] = None
            f.write(json.dumps(post, ensure_ascii=False) + "\n")
    
    print(f"✅ Written: {outpath}")
    print(f"📝 Lines: {len(all_posts)}")
    
    # Verify
    with open(outpath, "r") as f:
        line_count = sum(1 for _ in f)
    assert line_count == len(all_posts), f"Line count mismatch: {line_count} vs {len(all_posts)}"
    print(f"✅ Verification passed: {line_count} lines")


if __name__ == "__main__":
    main()
