#!/usr/bin/env python3
"""
store-threads.py — Batch store crawl results to Threads API

Reads posts from stdin (one JSON object per line) or from a JSONL file,
then POSTs each to the Threads API.

Usage:
  python3 store-threads.py --file posts.jsonl
  cat posts.jsonl | python3 store-threads.py --stdin

Or with keyword tag:
  python3 store-threads.py --file posts.jsonl --keyword "suntik kurus"
"""

import argparse
import json
import sys
import time
import urllib.request
import urllib.error

API_BASE = "http://localhost:3000"


def store_post(content, url, postDateTime, likes=0, replies=0, reposts=0, views=None, keyword=None, delay=0.2):
    """POST a single post to the Threads API. Returns (success, response)."""
    data = {
        "content": content,
        "url": url,
        "postDateTime": postDateTime,
        "likes": likes,
        "replies": replies,
        "reposts": reposts,
        "views": views,
    }
    
    if keyword:
        data["keyword"] = keyword
    
    payload = json.dumps(data).encode("utf-8")
    req = urllib.request.Request(
        f"{API_BASE}/api/threads",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            result = json.loads(resp.read().decode())
            time.sleep(delay)  # Rate limit protection
            return True, result
    except urllib.error.HTTPError as e:
        body = e.read().decode() if e.fp else str(e)
        return False, f"HTTP {e.code}: {body}"
    except Exception as e:
        return False, str(e)


def main():
    parser = argparse.ArgumentParser(description="Store crawl results to Threads API")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--file", help="JSONL file to read from")
    group.add_argument("--stdin", action="store_true", help="Read JSONL from stdin")
    parser.add_argument("--keyword", help="Keyword to tag posts with")
    parser.add_argument("--delay", type=float, default=0.2, help="Delay between POSTs (seconds)")
    args = parser.parse_args()
    
    # Read posts
    posts = []
    source = args.file or "stdin"
    
    if args.file:
        with open(args.file, "r") as f:
            for line in f:
                line = line.strip()
                if line:
                    posts.append(json.loads(line))
    else:
        for line in sys.stdin:
            line = line.strip()
            if line:
                posts.append(json.loads(line))
    
    print(f"📂 Reading {len(posts)} post(s) from {source}")
    
    # Store each post
    success_count = 0
    fail_count = 0
    ids = []
    
    for i, post in enumerate(posts):
        ok, result = store_post(
            content=post["content"],
            url=post.get("url", ""),
            postDateTime=post.get("postDateTime", ""),
            likes=post.get("likes", 0),
            replies=post.get("replies", 0),
            reposts=post.get("reposts", 0),
            views=post.get("views"),
            keyword=args.keyword,
            delay=args.delay,
        )
        
        if ok:
            success_count += 1
            ids.append(result.get("id", "unknown"))
            print(f"  ✅ [{i+1}/{len(posts)}] {result.get('id', 'ok')}")
        else:
            fail_count += 1
            print(f"  ❌ [{i+1}/{len(posts)}] {result}")
    
    print(f"\n📊 Results: {success_count} stored, {fail_count} failed")
    if ids:
        print(f"🆔 IDs: {', '.join(ids[:5])}{'...' if len(ids) > 5 else ''}")


if __name__ == "__main__":
    main()
