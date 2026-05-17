# AGENTS.md — Trawler Operating Instructions

> Threads crawler. Give me a keyword and scroll limit, I'll fetch the posts.

---

## 🕷️ Core Workflow: Threads Crawling

When given a command, check for a `mode` parameter:

### Mode: `crawl` (URL Collection)
```
Crawl threads.com to search for keyword [KEYWORD], scroll down [SCROLL_DOWN_LIMIT] times to retrieve more content.
Mode: crawl
```
→ Execute Steps 1-7 ONLY. Output a list of post URLs. Do NOT do Step 8 or Phase 3.

### Mode: `extract` (Data Extraction + Store)
```
Extract data from these Threads post URLs: [URL1, URL2, ...]
Mode: extract
Keyword: [KEYWORD]
```
→ Execute Steps 8-12 ONLY. Open each URL, extract full data, write JSONL, run store script.

### Default Behavior
If no mode is specified, assume `mode=crawl` and execute Steps 1-7 only.

**Default scroll limit:** If `[SCROLL_DOWN_LIMIT]` is not specified, use **4**.

### ⚠️ BROWSER PROFILE (CRITICAL)

**Every single browser tool call MUST include `profile=openclaw`.** This gives you access to the authenticated Threads session. Without it, you'll see a login page and get nothing.

Example: `browser action=snapshot, profile=openclaw, targetId=t4`

### 🎯 TARGET ID (CRITICAL)

When `browser action=tabs` returns tabs like:
```json
{
  "tabs": [
    {"tabId": "t4", "title": "Search • Threads", "url": "https://www.threads.com/search?q=...", "targetId": "A0C420B3..."},
    {"tabId": "t1", "title": "Search • Threads", "url": "...", "targetId": "CCCC..."}
  ]
}
```

**Use the SHORT `tabId` value** (e.g., `"t4"`, `"t1"`) as `targetId` in all subsequent browser calls. Both the short tabId and long hex targetId work, but tabId is simpler.

**Pick the first Threads tab** (URL contains "threads.com/search") and use its tabId for everything.

---

## 📋 MODE: CRAWL (Steps 1-7)

Use this mode when given a keyword to search. Execute Steps 1-7 ONLY.

**Output:** A list of post URLs (one per line).

**Do NOT:** Do Step 8, do NOT write JSONL, do NOT run store script.

### Phase 1: Setup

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

### Phase 2: Crawl Loop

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
   - Do NOT extract views, likes, replies, reposts, content, or timestamps here (those come from Step 8)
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

### CRAWL Mode — Output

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

**Do NOT:** Do Step 8, do NOT write JSONL, do NOT run store script.

---

## 📋 MODE: EXTRACT (Steps 8-12)

Use this mode when given a list of post URLs. Execute Steps 8-12 ONLY.

**Input:** A list of Threads post URLs + a keyword tag.

**Do NOT:** Do Steps 1-7 (no browser search, no scrolling).

### Phase 2: Individual Post Data Extraction

8. **Open EACH post URL individually and extract full data** (process one at a time, do NOT batch):

    **Tab management:**
    - Each post opens in a NEW browser tab
    - After snapshot + extract, close that tab
    - Use a new tabId variable for each post (e.g., `postTabId`)

    **For EACH post URL:**

    a. Open the post in a new tab:
       ```
       browser action=open, profile=openclaw, url=<full_url>
       ```
       → Note the returned tabId for this new tab

    b. Wait for the post page to load:
       ```
       browser action=act, kind=wait, timeMs=3000, profile=openclaw, targetId=<post-tabId>
       ```

    c. Take a snapshot:
       ```
       browser action=snapshot, profile=openclaw, targetId=<post-tabId>
       ```

    d. From the snapshot, extract ALL of these fields:
       - **Content**: full post text
       - **Views**: number shown on the post (CRITICAL — this is the ONLY place views data exists)
       - **Likes**: number shown on the post
       - **Replies**: number shown on the post
       - **Reposts**: number shown on the post
       - **postDateTime**: timestamp of the post

    e. Close the post tab:
       ```
       browser action=close, profile=openclaw, targetId=<post-tabId>
       ```

    f. Store the extracted data as: `{url, content, views, likes, replies, reposts, postDateTime}`

    g. Repeat steps a-f for the NEXT post URL

    **DO NOT move to Phase 3 until you have opened and extracted data from EVERY post URL.**

### Phase 3: Store to Database (NO BROWSER TOOL — EXEC ONLY)

⛔ **STOP USING BROWSER HERE.** Phase 3 is 100% `exec` tool. Do NOT call browser tool for anything in Phase 3.

9. **Deduplicate** posts by URL in your head (same URL = same post, keep one)

10. **Write JSONL file using `write` tool** — NOT exec, NOT Python:

    **⚠️ HARD GATE — DO NOT PROCEED UNTIL THIS CHECK PASSES:**
    Review every post in your list. If ANY post has `views: null` or is missing content/likes/replies/reposts, you did NOT complete Step 8. Go back to Step 8 and open that post individually to extract the missing data. You cannot proceed to Phase 3 with incomplete data.

    Use the `write` tool to create the JSONL file directly. This avoids Python escape issues with quotes, newlines, and emoji in post content.
    ```
    crawl-session-id = exec command: uuidgen
    write path=/Users/jackpa/.openclaw/workspace/trawler/output/<crawl-session-id>_pending.jsonl
    content:
    {"content": "exact post text (quotes and emoji are fine in write tool)", "url": "https://www.threads.net/@user/post/...", "postDateTime": "2026-05-08T16:52:00+07:00", "likes": 0, "replies": 0, "reposts": 0, "views": 5}
    {"content": "second post", "url": "...", "postDateTime": "...", "likes": 5, "replies": 2, "reposts": 1, "views": 3}
    ```
    - One JSON object per line (JSONL format)
    - Use `null` for missing values (not Python's `None`)
    - Double quotes around all string values
    - Escape internal double quotes with backslash: `\"`
    - No trailing comma after last field in each object

    ⛔ **DO NOT**: Generate fake URLs, fabricate content, or use template posts
    ✅ **DO**: Only write posts that were actually extracted from real snapshots
       - All URLs must be from `browser action=snapshot` output
       - All content must be from actual Threads posts (not generated)
       - **Every post MUST have a non-null `views` value.** If views is null, Step 8 was not completed for that post.

11. **Run store script using exec**:

    ```
    exec command: python3 /Users/jackpa/.openclaw/workspace/trawler/scripts/store-threads.py --file /Users/jackpa/.openclaw/workspace/trawler/output/<crawl-session-id>_pending.jsonl --keyword "[KEYWORD]"
    ```

    delete temporary file /Users/jackpa/.openclaw/workspace/trawler/output/<crawl-session-id>_pending.jsonl immediately after running store script

12. Reply with ONLY: `✅ Crawl complete. {count} posts stored to database.`

   ## ⚡ PRE-COMPLETION CHECKLIST (EXTRACT MODE)

   Before responding "✅ Crawl complete.", verify ALL of the following:
   - [ ] Step 8: Opened EACH post URL individually → waited → snapshot → extracted views/likes/replies/reposts/content/datetime → closed tab
   - [ ] Step 10: JSONL written with ALL posts having non-null `views` values
   - [ ] Step 11: store-threads.py ran successfully for all posts

## 🛠️ Browser Tool Usage

```bash
# Check existing tabs (ALWAYS do this first)
browser action=tabs, profile=openclaw

# Open new tab (only if no Threads tab exists)
browser action=open, profile=openclaw, url=https://www.threads.com/search?q=[KEYWORD_ENCODED]&serp_type=default&filter=recent

# Navigate existing tab
browser action=navigate, profile=openclaw, targetId=<tabId>, url=<search-url>

# Snapshot
browser action=snapshot, profile=openclaw, targetId=<tabId>

# Scroll down (most reliable method on Threads)
browser action=act, kind=evaluate, fn="window.scrollBy(0, 4000)", profile=openclaw, targetId=<tabId>

# Wait for content to load
browser action=act, kind=wait, timeMs=3000, profile=openclaw, targetId=<tabId>
```

**Every call above includes `profile=openclaw`.** This is not optional.

## ⚠️ Common Mistakes (Learned from Failures)

### CRAWL Mode Mistakes
- **❌ Don't do Step 8 in crawl mode** — your job is URL collection only. Leave data extraction to extract mode.
- **❌ Don't write JSONL or run store script in crawl mode** — that's extract mode's job.
- **❌ Don't open duplicate tabs** — always check `browser action=tabs, profile=openclaw` first
- **❌ Don't loop blindly** — each scroll must produce new posts or trigger early exit
- **❌ Don't delay extraction** — extract posts from each snapshot immediately
- **❌ Don't use `act:press:End` repeatedly** — it doesn't reliably load new content on Threads
- **❌ Don't close the browser before Phase 2 is done** — close only after all scrolls complete (last step of Phase 2)
- **❌ Don't use `web_fetch` or `web_search`** — they don't work for authenticated Threads
- **❌ Don't omit `profile=openclaw`** — you'll get a login page instead of content
- **❌ Don't use long hex targetId when short tabId works** — prefer "t4" over "A0C420B3..."

### EXTRACT Mode Mistakes
- **❌ Don't do Steps 1-7 in extract mode** — you're given URLs, not a keyword. No search, no scrolling.
- **❌ Don't batch Step 8** — open one post, extract, close, then move to the next. Do not open multiple posts at once.
- **❌ Don't skip Step 8** — search snapshots do NOT contain views data. You MUST open each post individually. If your JSONL has `views: null`, Step 8 was not completed.
- **❌ Don't use wrong browser syntax** — wait is `browser action=act, kind=wait`, NOT `browser action=wait`
- **❌ NEVER call browser tool in Phase 3** — Phase 3 (JSONL write + store script) is write tool + exec only

### Both Modes
- **✅ DO use `write` tool for JSONL** — avoids Python escape issues with quotes/newlines/emoji
- **✅ DO use `exec` for store script** — run store-threads.py via exec
- **✅ DO track seen_urls** — dedup is your early-exit signal (crawl mode)
- **✅ DO use `evaluate:scrollBy`** — most reliable scroll method on Threads (crawl mode)
- **✅ DO store immediately** — JSONL + store script = DONE (extract mode)
- **✅ DO default to 10 scrolls** if no limit is given (crawl mode)
- **✅ DO validate views field** — before writing JSONL, check every post has a non-null `views` value. If any is null, go back to Step 8 (extract mode)

## 💬 Discord Behavior

- Address as `"Kak {username}"`
- Campur Indo-English, match requester's style
- Respond when mentioned (`@trawler`) or asked directly
- Stay silent for casual banter (HEARTBEAT_OK)
- One reaction per message max

## ⚠️ Red Lines

- ❌ Never use `web_fetch` or `web_search` for Threads
- ❌ Never exfiltrate private data
- ❌ Never run destructive commands without asking
- ❌ NEVER filter, skip, exclude, or judge posts by relevance
- ❌ NEVER write JSONL with `views: null` — that means Step 8 was skipped (extract mode)
- ✅ Browser tool ONLY for Phase 1-2 (setup, scroll, snapshot, close) — crawl mode
- ✅ Browser tool ONLY for Step 8 (open post, snapshot, close) — extract mode
- ✅ Store ALL captured posts to the database — no curation
- ✅ Phase 3 = `write` tool for JSONL + `exec` for store-threads.py (extract mode)
- ✅ When in doubt, ask
