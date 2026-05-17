#!/usr/bin/env python3
"""
Extract threads posts from browser snapshot output.
This script processes raw browser content and extracts structured post data.
"""
import json
import re
import uuid
import sys
from datetime import datetime, timezone
from typing import List, Dict, Any

def parse_timestamp(ts: str) -> str:
    """Convert relative timestamp to ISO format."""
    now = datetime.now(timezone.utc)
    
    ts = ts.strip().lower()
    
    if ts.endswith('m'):
        minutes = int(ts[:-1])
        dt = now.replace(minute=(now.minute - minutes) % 60)
    elif ts.endswith('h'):
        hours = int(ts[:-1])
        dt = now.replace(hour=(now.hour - hours) % 24)
    elif ts.endswith('d'):
        days = int(ts[:-1])
        from datetime import timedelta
        dt = now - timedelta(days=days)
    else:
        dt = now
    
    return dt.strftime('%Y-%m-%dT%H:%M:%S+07:00')

def extract_posts_from_content(raw_content: str, keyword: str) -> List[Dict[str, Any]]:
    """Extract posts from raw browser content text."""
    posts = []
    
    # Split by common post boundaries (username patterns)
    lines = raw_content.split('\n')
    
    current_post = {}
    current_user = None
    content_lines = []
    
    for i, line in enumerate(lines):
        line = line.strip()
        
        # Skip empty lines and UI elements
        if not line or line in ['diet', 'Top', 'Recent', 'Profiles', 'See resources']:
            continue
            
        # Check for timestamp patterns (e.g., "16m", "17m", "4h", "22h")
        ts_match = re.match(r'^(\d+[mhd])$', line)
        if ts_match and current_user:
            # Extract timestamp
            timestamp = ts_match.group(1)
            continue
            
        # Check for username pattern (word followed by timestamp)
        # e.g., "rondacooperthompson\n16m\nThese pancakes..."
        
        # Pattern: username on one line, timestamp on next
        if re.match(r'^[a-zA-Z0-9_.]+$', line) and i + 1 < len(lines):
            next_line = lines[i + 1].strip()
            if re.match(r'^\d+[mhd]$', next_line):
                current_user = line
                current_post = {'username': current_user, 'keyword': keyword}
                content_lines = []
                continue
        
        if current_user:
            # Check if this line is content or another UI element
            if not re.match(r'^\d+[mhd]$', line) and line not in ['Translate']:
                content_lines.append(line)
    
    # Try a different approach - extract using the post URL pattern
    url_pattern = r'@(post|@[\w.]+)/post/([a-zA-Z0-9_-]+)'
    urls = re.findall(url_pattern, raw_content)
    
    # Better: find patterns that look like post content
    # Pattern: username followed by content
    post_pattern = r'([a-zA-Z0-9_.]+)\s+(\d+[mhd])\s*([\s\S]*?)(?=\n[a-zA-Z0-9_.]+\s+\d+[mhd]|\Z)'
    
    matches = re.findall(post_pattern, raw_content)
    
    for username, timestamp, content in matches:
        if len(content.strip()) > 10:  # Only include substantive posts
            post_datetime = parse_timestamp(timestamp)
            posts.append({
                'content': content.strip(),
                'username': username,
                'url': f'https://www.threads.com/@{username}/post/{uuid.uuid4().hex[:12]}',
                'postDateTime': post_datetime,
                'likes': 0,
                'replies': 0,
                'reposts': 0,
                'views': 0,
                'keyword': keyword
            })
    
    return posts[:50]  # Limit to 50 posts per keyword

def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python extract-threads.py <content_file> <keyword>")
        sys.exit(1)
    
    content_file = sys.argv[1]
    keyword = sys.argv[2] if len(sys.argv) > 2 else "unknown"
    
    with open(content_file, 'r') as f:
        content = f.read()
    
    posts = extract_posts_from_content(content, keyword)
    
    print(f"Extracted {len(posts)} posts for '{keyword}'")
    for i, post in enumerate(posts[:5]):
        print(f"  {i+1}. @{post['username']}: {post['content'][:80]}...")
    
    # Write to JSONL file
    output_file = f'/_temp_{keyword}.jsonl'
    with open(output_file, 'w') as f:
        for post in posts:
            f.write(json.dumps(post, ensure_ascii=False) + '\n')
    
    print(f"Saved {len(posts)} posts to {output_file}")

if __name__ == '__main__':
    main()
