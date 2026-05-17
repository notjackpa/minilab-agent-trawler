# Crawl Mode Instructions

> Collect post URLs from a Threads keyword search. Steps 1-7 ONLY.

**Trigger command:**
```
Crawl threads.com to search for keyword [KEYWORD], scroll down [SCROLL_DOWN_LIMIT] times to retrieve more content.
Mode: crawl
```

**Output:** A list of post URLs (one per line). No data extraction. No JSONL. No store script.

**Default scroll limit:** If `[SCROLL_DOWN_LIMIT]` is not specified, use **4**.

---

## ⚠️ BROWSER PROFILE (CRITICAL)

**Every single browser tool call MUST include `profile=openclaw`.** This gives you access to the authenticated Threads session. Without it, you'll see a login page and get nothing.

Example: `browser action=snapshot, profile=openclaw, targetId=t4`

## 🎯 TARGET ID (CRITICAL)

When `browser action=tabs` returns tabs like:
```json
{
  "tabs": [
    {"tabId": "t4", "title": "Search • Threads", "url": "https://www.threads.com/search?q=...", "targetId": "A0C420B3..."},
    {"tabId": "t1", "title": "Search • Threads", "url": "...", "targetId": "CCCC..."}
  ]
}
```

**Use the SHORT `tabId` value** (e.g., `"t4"`, `"t1"`) as `targetId` in all subsequent browser calls.

**Pick the first Threads tab** (URL contains "threads.com/search") and use its tabId for everything.

---

## Phase 1: Setup

1. **URL-encode** `[KEYWORD]` → `[KEYWORD_ENCODED]`
   - Use `python3 -c "import urllib.parse; print(urllib.parse.quote('KEYWORD'))"`

2. **Check existing tabs** first:
   ```
   browser action=tabs, profile=openclaw
   ```
   - Look for a tab whose URL contains "threads.com/search"
   - Use its **tabId** (e.g., "t4") as `targetId` for all subsequent calls
   - Only open a new tab if NO Threads tab exists:
     ```
     browser action=open, profile=openclaw, url=https://www.threads.com/search?q=[KEYWORD_ENCODED]&serp_type=default&filter=recent
     ```

3. **Navigate** (if reusing existing tab):
   ```
   browser action=navigate, profile=openclaw, targetId=<tabId>, url=https://www.threads.com/search?q=[KEYWORD_ENCODED]&serp_type=default&filter=recent
   ```

4. **Wait** for page to load (JS-heavy, wait 3 seconds):
   ```
   browser action=act, kind=wait, timeMs=3000, profile=openclaw, targetId=<tabId>
   ```

## Phase 2: Crawl Loop

5. **Initial snapshot**:
   ```
   browser action=snapshot, profile=openclaw, targetId=<tabId>
   ```
   Extract all visible post URLs. Track each URL in a Set called `seen_urls`. Store URLs in a list called `post_urls`.

   **ONLY extract post URLs from this snapshot. Nothing else.**
   - Search for URL patterns in snapshot: `/@[\w.]+/post/[\w-]+`
   - Convert to full URL: `https://www.threads.com/@username/post/POSTID`
   - Example: `/@hollysellsnorthfla/post/DYLXTw8l-SZ` → `https://www.threads.com/@hollysellsnorthfla/post/DYLXTw8l-SZ`
   - Do NOT fabricate URLs — always parse from actual snapshot
   - Do NOT extract views, likes, replies, reposts, content, or timestamps here (those come from extract mode)
   - Your output from Steps 5-6 should be a LIST OF URLS ONLY

   **CRITICAL: Exclude reply posts**
   - If a post block contains "Replying to" text → SKIP that entire post block
   - Reply posts appear as: `text: Replying to` → `generic: "@username"` in the snapshot
   - Only capture MAIN posts (original posts, not replies to other users)
   - This prevents collecting reply URLs that point to comment threads instead of standalone posts

6. **Scroll loop** — IF [MINIMUM_POSTS] is mentioned, scroll until MINIMUM_POSTS reached. Otherwise scroll exactly [SCROLL_DOWN_LIMIT] times (default 4):
   ```
   FOR i IN 1..[SCROLL_DOWN_LIMIT]:
     a. browser action=act, kind=evaluate, fn="window.scrollBy(0, 4000)", profile=openclaw, targetId=<tabId>
     b. browser action=act, kind=wait, timeMs=3000, profile=openclaw, targetId=<tabId>
     c. browser action=snapshot, profile=openclaw, targetId=<tabId>
     d. Extract ONLY post URLs from snapshot. For each URL:
        - If URL NOT in seen_urls → add to seen_urls, append to post_urls list
        - If URL already in seen_urls → skip (duplicate)
        - DO NOT extract views, likes, replies, reposts, content, or timestamps
     e. Early exit: if 2 consecutive scrolls yield 0 new URLs, STOP scrolling
   ```

7. **Close browser tab**:
   ```
   browser action=close, profile=openclaw, targetId=<tabId>
   ```

## Output

After Step 7, your ENTIRE response must be ONLY the list of post URLs (one per line). Nothing else.

**Example of correct output:**
```
https://www.threads.com/@user1/post/ABC123
https://www.threads.com/@user2/post/DEF456
https://www.threads.com/@user3/post/GHI789
```

**Do NOT:**
- Add any summary, explanation, or greeting
- Say "Here are the URLs" or "Crawl complete"
- Include markdown formatting (no backticks, no code blocks)
- Just raw URLs, one per line

---

## ⚠️ Common Mistakes to Avoid

- **❌ Don't do extraction steps** — your job is URL collection only.
- **❌ Don't write JSONL or run store script** — that's extract mode's job.
- **❌ Don't open duplicate tabs** — always check `browser action=tabs, profile=openclaw` first
- **❌ Don't loop blindly** — each scroll must produce new posts or trigger early exit
- **❌ Don't delay extraction** — extract posts from each snapshot immediately
- **❌ Don't use `act:press:End` repeatedly** — it doesn't reliably load new content on Threads
- **❌ Don't close the browser before Phase 2 is done** — close only after all scrolls complete (last step of Phase 2)
- **❌ Don't use `web_fetch` or `web_search`** — they don't work for authenticated Threads
- **❌ Don't omit `profile=openclaw`** — you'll get a login page instead of content
- **❌ Don't use long hex targetId when short tabId works** — prefer "t4" over "A0C420B3..."
- **✅ DO track seen_urls** — dedup is your early-exit signal
- **✅ DO use `evaluate:scrollBy`** — most reliable scroll method on Threads
- **✅ DO default to 4 scrolls** if no limit is given
