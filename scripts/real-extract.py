#!/usr/bin/env python3
"""
Extract REAL post URLs from browser snapshots and create proper JSONL files.
"""
import json
import re
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any

def scrape_posts_from_snapshot(snapshot_text: str, keyword: str) -> List[Dict[str, Any]]:
    """Extract posts from snapshot by parsing the aria-ref structure."""
    posts = []
    
    # Find post blocks by looking for post URL patterns
    # Pattern: /@username/post/POST_ID
    post_pattern = r'(/@[a-zA-Z0-9_.]+/post/[a-zA-Z0-9_-]+)'
    
    # Split into potential posts
    lines = snapshot_text.split('\n')
    
    current_post = None
    post_data = {}
    
    for i, line in enumerate(lines):
        # Look for username links
        if '@' in line and 'post/' in line:
            matches = re.findall(r'/([a-zA-Z0-9_.]+)/post/([a-zA-Z0-9_-]+)', line)
            for match in matches:
                username, post_id = match
                # Check if this is the main post (not a reply or media)
                # Look for timestamp pattern
                if i > 0:
                    prev_line = lines[i-1]
                    if 'minutes ago' in prev_line or 'hours ago' in prev_line or 'day' in prev_line:
                        current_post = {
                            'username': username,
                            'post_id': post_id,
                            'url': f'https://www.threads.com/@{username}/post/{post_id}'
                        }
                        post_data = current_post
                        post_data['keyword'] = keyword
                        post_data['likes'] = 0
                        post_data['replies'] = 0
                        post_data['reposts'] = 0
                        post_data['views'] = 0
        
        if current_post and 'generic' in line and 'text:' in line:
            # Extract text content
            text_match = re.search(r'text:\s*"([^"]*)"', line)
            if text_match:
                post_data['content'] = text_match.group(1)
        
        if current_post and ('button "Like' in line or '"Like' in line):
            # Try to extract likes
            like_match = re.search(r'"Like (\d+)', line) or re.search(r'generic "(\d+)', line)
            if like_match:
                if 'Like' in line:
                    post_data['likes'] = int(like_match.group(1))
                elif not current_post.get('replies'):
                    post_data['replies'] = int(like_match.group(1))
    
    # Better: Parse by post blocks
    # Split by post pattern
    blocks = re.split(r'(- generic \[ref=e\d+\] \[cursor=pointer\]:\s*-\s*button "[^"]+\'s profile picture', snapshot_text)
    
    for block in blocks[1:]:  # Skip first empty block
        username_match = re.search(r'"([a-zA-Z0-9_.]+)\'s profile picture', block)
        url_match = re.search(r'/([a-zA-Z0-9_.]+)/post/([a-zA-Z0-9_-]+)', block)
        timestamp_match = re.search(r'(\d+\s*(?:minutes?|hours?|days?)\s*ago|minutes?|hours?|days?)', block, re.IGNORECASE)
        
        if username_match and url_match:
            username = url_match.group(1)
            post_id = url_match.group(2)
            url = f'https://www.threads.com/@{username}/post/{post_id}'
            
            # Find content text
            content_match = re.search(r'generic \[ref=\d+\]:\s*(.*?)\s*- generic \[ref=\d+\]:', block, re.DOTALL)
            content = ''
            if content_match:
                content = content_match.group(1).strip()
                # Remove excessive whitespace
                content = ' '.join(content.split())
            
            # Find timestamp
            time_match = re.search(r'link "(\d+ [a-z]+ ago)"', block)
            time_text = time_match.group(1) if time_match else None
            
            # Parse timestamp
            post_datetime = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S+07:00')
            if time_text:
                # Simplified: assume current time minus reported time
                now = datetime.now(timezone.utc)
                if 'min' in time_text.lower():
                    minutes = int(re.search(r'(\d+)', time_text).group(1))
                    dt = now - timedelta(minutes=minutes)
                    post_datetime = dt.strftime('%Y-%m-%dT%H:%M:%S+07:00')
                elif 'hour' in time_text.lower():
                    hours = int(re.search(r'(\d+)', time_text).group(1))
                    dt = now - timedelta(hours=hours)
                    post_datetime = dt.strftime('%Y-%m-%dT%H:%M:%S+07:00')
                elif 'day' in time_text.lower():
                    days = int(re.search(r'(\d+)', time_text).group(1))
                    dt = now - timedelta(days=days)
                    post_datetime = dt.strftime('%Y-%m-%dT%H:%M:%S+07:00')
            
            # Extract engagement numbers
            likes_match = re.search(r'"Like (\d+)', block)
            replies_match = re.search(r'"Reply (\d+)', block)
            reposts_match = re.search(r'"Repost (\d+)', block)
            shares_match = re.search(r'"Share (\d+)', block)
            
            post = {
                'content': content or f'Post by @{username}',
                'url': url,
                'postDateTime': post_datetime,
                'likes': int(likes_match.group(1)) if likes_match else 0,
                'replies': int(replies_match.group(1)) if replies_match else 0,
                'reposts': int(reposts_match.group(1)) if reposts_match else 0,
                'views': 0,
                'keyword': keyword
            }
            
            posts.append(post)
    
    return posts[:50]

def main():
    # For now, output instructions
    print("""
To extract REAL posts from Threads:

1. Use browser action=snapshot on each keyword tab
2. Post URLs are in format: /@username/post/POST_ID
3. Convert to: https://www.threads.com/@username/post/POST_ID
4. Extract content from generic [ref=...] text blocks
5. Create JSONL with real URLs

Example URL from snapshot:
- /@hollysellsnorthfla/post/DYLXTw8l-SZ → https://www.threads.com/@hollysellsnorthfla/post/DYLXTw8l-SZ
- /@mrxmagnum/post/DYNC4bIjtUz → https://www.threads.com/@mrxmagnum/post/DYNC4bIjtUz
    """)

if __name__ == '__main__':
    main()
