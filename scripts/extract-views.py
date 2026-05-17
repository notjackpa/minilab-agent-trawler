#!/usr/bin/env python3
"""
Extract views count from multiple Threads post pages.
Usage: python3 extract-views.py --url https://www.threads.com/@user/post/ID
"""

import re
import argparse
from bs4 import BeautifulSoup

def extract_views(html_content):
    """Extract views count from HTML"""
    # Pattern: "X views" where X is a number
    match = re.search(r'(\d+)\s+views', html_content)
    if match:
        return int(match.group(1))
    return None

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--file', required=True, help='HTML file content')
    args = parser.parse_args()
    
    with open(args.file, 'r') as f:
        html = f.read()
    
    views = extract_views(html)
    print(f"Views: {views}")
