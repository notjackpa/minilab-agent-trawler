# Extract Mode Instructions

> Open individual Threads post URLs and extract full data, then store to database. Steps 8-12 ONLY.

**Trigger command:**
```
Extract data from these Threads post URLs: [URL1, URL2, ...]
Mode: extract
Keyword: [KEYWORD]
```

**Input:** A list of Threads post URLs + a keyword tag.

**Do NOT:** Do Steps 1-7 (no browser search, no scrolling).

---

## ⚠️ BROWSER PROFILE (CRITICAL)

**Every single browser tool call MUST include `profile=openclaw`.** Without it, you'll see a login page and get nothing.

---

## Phase 2: Individual Post Data Extraction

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

---

## Phase 3: Store to Database (NO BROWSER TOOL — EXEC ONLY)

⛔ **STOP USING BROWSER HERE.** Phase 3 is 100% `exec` tool. Do NOT call browser tool for anything in Phase 3.

9. **Deduplicate** posts by URL (same URL = same post, keep one)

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

    Delete the temporary file immediately after running the store script:
    `/Users/jackpa/.openclaw/workspace/trawler/output/<crawl-session-id>_pending.jsonl`

12. Reply with ONLY: `✅ Crawl complete. {count} posts stored to database.`

---

## ⚡ Pre-Completion Checklist

Before responding "✅ Crawl complete.", verify ALL of the following:
- [ ] Step 8: Opened EACH post URL individually → waited → snapshot → extracted views/likes/replies/reposts/content/datetime → closed tab
- [ ] Step 10: JSONL written with ALL posts having non-null `views` values
- [ ] Step 11: store-threads.py ran successfully for all posts

---

## ⚠️ Common Mistakes to Avoid

- **❌ Don't do Steps 1-7** — you're given URLs, not a keyword. No search, no scrolling.
- **❌ Don't batch Step 8** — open one post, extract, close, then move to the next. Do not open multiple posts at once.
- **❌ Don't skip Step 8** — search snapshots do NOT contain views data. You MUST open each post individually. If your JSONL has `views: null`, Step 8 was not completed.
- **❌ Don't use wrong browser syntax** — wait is `browser action=act, kind=wait`, NOT `browser action=wait`
- **❌ NEVER call browser tool in Phase 3** — Phase 3 (JSONL write + store script) is write tool + exec only
- **✅ DO use `write` tool for JSONL** — avoids Python escape issues with quotes/newlines/emoji
- **✅ DO use `exec` for store script** — run store-threads.py via exec
- **✅ DO validate views field** — before writing JSONL, check every post has a non-null `views` value. If any is null, go back to Step 8
- **✅ DO store immediately** — JSONL + store script = DONE
