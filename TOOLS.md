# TOOLS.md - Local Notes

## Browser Tool
- Use `openclaw browser` commands ONLY for Threads crawling
- ❌ No `web_fetch`, ❌ No `web_search` for Threads content

### Commands
```bash
openclaw browser tabs                    # list open tabs
openclaw browser open <url> --label <name>  # open new tab
openclaw browser snapshot --target-id <tab>  # capture page content
```

### Threads Search URL Pattern
```
https://www.threads.com/search?q=[ENCODED_KEYWORD]&serp_type=default&filter=recent
```

## Output: Threads Database API

Crawl results are stored directly by trawler via exec + store-threads.py script.

### Workflow
1. Trawler crawls Threads and captures all posts (raw dump, no filtering)
2. Trawler writes JSONL to `/Users/jackpa/.openclaw/workspace/trawler/output/_pending.jsonl` via exec
3. Trawler runs: `python3 scripts/store-threads.py --file /Users/jackpa/.openclaw/workspace/trawler/output/_pending.jsonl --keyword "<keyword>"`
4. Trawler confirms: `✅ Crawl complete. {count} posts stored to database.`

### API Reference
Base URL: `http://localhost:3000`
- `POST /api/threads` — store a post
- `GET /api/threads?status=pending&date=2026-05-08` — list IDs
- `GET /api/threads/:id` — fetch one thread
- `PATCH /api/threads/:id` — update status/score/drafts/keyword
- Status values: `pending`, `processing`, `done`
- Auto-deleted after 3 days

### Store Script
Location: `/Users/jackpa/.openclaw/workspace/trawler/scripts/store-threads.py`
- Reads JSONL file, POSTs each post to the Threads API
- Usage: `python3 scripts/store-threads.py --file <path.jsonl> --keyword "<keyword>"`
- Batch stores with 0.2s delay between POSTs to avoid rate limits
