# Memory - Long-term

## 🚀 CURRENT: GLP-1 Monitor V6 — 3-Batch Architecture (April 2026)

### V6 Architecture (Updated 2026-04-10)
V6 uses **3 sequential batches** (A, B, C) with **16 keywords** total. Faster than V5, more parallelizable than single-job V6.

### V6 Keyword Distribution (16 total)
| Batch | Keywords | Category | Start Time |
|-------|----------|----------|------------|
| **A** | diet, wegovy, ozempic, mounjaro, glp-1, glp1 | Brand & Drug Names | 06:30 WIB |
| **B** | retatrutide, dokter gizi, turun berat badan, obesitas, gemuk | Conditions + Intent | 07:00 WIB |
| **C** | gendut, turun bb, prossi, lighthouse, halofit | Layman + Brands | 07:30 WIB |

### V6 Key Features
| Feature | Detail |
|---------|--------|
| **Keywords** | 16 total across 3 batches |
| **Batches** | 3 sequential (A → B → C) |
| **Aggregation** | AGGREGATIONS-V6.md (runs at 07:50 WIB) |
| **Runtime** | ~50 minutes total (06:30-07:50 WIB) |
| **Schedule** | Daily 06:30-07:50 WIB |
| **Auth** | Cookie injection (`~/.openclaw/threads_session.json`) |
| **Browser** | `profile=openclaw` (no Chrome relay) |
| **Platform** | Threads only |
| **Geo Focus** | Indonesia ONLY (exclude MY/SG/other) |
| **Date Window** | 48 hours (posts >48h excluded) |
| **URL Capture** | REQUIRED (100% target) |
| **Content** | Full verbatim (no character limit) |

### V6 Output Structure (Updated 2026-04-27 — Restructured)
```
glp1-monitor/
├── config/                     ← active instruction files (-restructured)
│   ├── INSTRUCTIONS-v6-batch-A-restructured.md
│   ├── INSTRUCTIONS-v6-batch-B-restructured.md
│   ├── INSTRUCTIONS-v6-batch-C-restructured.md
│   ├── AGGREGATIONS-V6-restructured.md
│   └── INSTRUCTIONS-v6.1-automation-restructured.md
├── state/
│   ├── captured-urls.txt       ← single source of truth (298 URLs)
│   └── url-log.md
├── runs/YYYY-MM-DD-HHmm/       ← dated run folders (auto-cleanup: >3 days)
│   ├── batch-A/{START-TIME}/
│   ├── batch-B/{START-TIME}/
│   ├── batch-C/{START-TIME}/
│   ├── step-15-master.md
│   ├── step-16-master.md
│   ├── step-17-emerging-themes.md
│   ├── step-18-influencers.md
│   ├── step-19-grey-market.md
│   ├── step-20-viral-posts.md
│   ├── step-21-priority-engagement.md
│   ├── step-22-strategic-insights.md
│   ├── posts-export.tsv
│   └── AGGREGATION-LOG.md
└── scripts/
    ├── crawl_threads_daily.py
    └── append_to_sheet.py
```

### Archive Structure
- `archive/runs-YYYY-MM-DD.tar.gz` — compressed historical runs (>3 days old)
- `archive-instructions/v5/` — all V5 instruction files (15 files)
- `archive-instructions/v6-experiments/` — V6 test/demo/legacy files

### V6 vs V5 Comparison
| Feature | V5 (Old) | V6 (New) |
|---------|----------|----------|
| **Keywords** | 90 | 16 |
| **Jobs** | 16 sequential | 3 batches + 1 aggregation |
| **Runtime** | 10 hours (01:00-11:00) | 50 minutes (08:00-08:50) |
| **Complexity** | High (15 sub-agents) | Medium (3 batches) |
| **Maintenance** | 15 instruction files | 4 files (3 batches + 1 aggregation) |

---

## 📚 Historical: V6 Simple Single-Job (April 2026, Deprecated)

### V6 Simple Architecture (2026-04-10 test run)
Initial V6 design used single job with 16 keywords. Replaced with 3-batch approach for better parallelization and error isolation.

**Test Run Results (2026-04-10):**
- 16 keywords searched
- 27 posts found (Indonesia-only, ≤48h)
- 3 high-score posts (≥7)
- 1 grey market seller detected
- Google Sheets integration via `gws` CLI

**Files:** `INSTRUCTIONS-v6-simple.md` (replaced by batch architecture)

---

## 📚 Historical: V5 Split Architecture (April 2026, Deprecated)

### V5 Architecture (2026-04-08 to 2026-04-10)
V5 ran as **16 sequential cron jobs** (15 sub-agents + 1 aggregation) with **90 keywords** across 8 tiers. Replaced by V6 on 2026-04-10.

### V5 Instruction Files
| File | Role | Job # | Time (WIB) |
|------|------|-------|------------|
| `INSTRUCTIONS-v5-high-A.md` | Tier 1 brands (7 kw) | 1 | 01:00 |
| `INSTRUCTIONS-v5-high-B.md` | Tier 1+2 (7 kw) | 2 | 01:40 |
| `INSTRUCTIONS-v5-high-C.md` | Tier 2 layman (7 kw) | 3 | 02:20 |
| `INSTRUCTIONS-v5-high-D.md` | Tier 2+4 (7 kw) | 4 | 03:00 |
| `INSTRUCTIONS-v5-high-E.md` | Tier 4 post-Lebaran (7 kw) | 5 | 03:40 |
| `INSTRUCTIONS-v5-high-F.md` | Tier 4 post-Lebaran (3 kw) | 6 | 04:20 |
| `INSTRUCTIONS-v5-medium-A.md` | Tier 3 metabolic (7 kw) | 7 | 05:00 |
| `INSTRUCTIONS-v5-medium-B.md` | Tier 3 metabolic (7 kw) | 8 | 05:40 |
| `INSTRUCTIONS-v5-medium-C.md` | Tier 3+5 (7 kw) | 9 | 06:20 |
| `INSTRUCTIONS-v5-medium-D.md` | Tier 5 safety (7 kw) | 10 | 07:00 |
| `INSTRUCTIONS-v5-medium-E.md` | Tier 5+6 (7 kw) | 11 | 07:40 |
| `INSTRUCTIONS-v5-medium-F.md` | Tier 6 discovery (4 kw) | 12 | 08:20 |
| `INSTRUCTIONS-v5-low-A.md` | Tier 7 grey market (7 kw) | 13 | 09:00 |
| `INSTRUCTIONS-v5-low-B.md` | Tier 7+8 (7 kw) | 14 | 09:40 |
| `INSTRUCTIONS-v5-low-C.md` | Tier 8 emerging (7 kw) | 15 | 10:20 |
| `AGGREGATIONS-V5.md` | Parent aggregation | 16 | 11:00 |

All files in: `archive-instructions/v5/` (archived)

### V5 Key Features
| Feature | Detail |
|---------|--------|
| **Keywords** | 90 total across 15 sub-agents (8 tiers) |
| **Auth** | Cookie injection (`~/.openclaw/threads_session.json`) |
| **Browser** | `profile=openclaw` (no Chrome relay) |
| **Schedule** | 16 jobs: 01:00–11:00 WIB, 40-min intervals |
| **Platform** | Threads only |
| **Geo Focus** | Indonesia ONLY (exclude MY/SG/other) |
| **Date Window** | 48 hours (updated 2026-04-10 based on run analysis) |
| **URL Capture** | REQUIRED (90% minimum, 100% target) |
| **Content** | Full verbatim (no character limit) |

### V5 Keyword Tiers (90 total)
| Tier | Category | Count | Priority |
|------|----------|-------|----------|
| 1 | Brand & Drug Names | 13 | High |
| 2 | Indonesian Layman Terms | 13 | High |
| 3 | Metabolic Frustration | 18 | Medium |
| 4 | Post-Lebaran Seasonal | 12 | Critical (April only) |
| 5 | Safety & Side Effects | 13 | Medium |
| 6 | Discovery & Consideration | 8 | Medium |
| 7 | Grey Market (track only, NEVER engage) | 13 | Low |
| 8 | Emerging / Watch List | 8 | Low |

### V5 Output Structure (per run) — ARCHIVED, paths no longer valid
```
[ARCHIVED — V5 deprecated, data in Google Sheets]
```

**Note:** V5 instruction files archived to `archive-instructions/v5/`. Run data archived to `archive/runs-2026-04-27.tar.gz`.

### V5 Validation Gates
1. **Per sub-agent**: Completion marker `Completed: N/N` in each subfolder's step-15 file
2. **Parent (AGGREGATIONS-V5.md)**: Validates all 15 subfolders exist before aggregating
3. **Geo Enforcement**: Indonesia ONLY — if ambiguous, EXCLUDE

### V5 Reporting
- **Per-keyword**: Discord update after each keyword (channelId `1491213429107855444`)
- **Final summary**: Discord after AGGREGATIONS-V5.md completes (~11:00 WIB)
- **Coverage**: All 90 keywords guaranteed across 16 jobs (no skipping)

### Seasonal Context (April 2026)
- **Post-Lebaran window**: ACTIVE (Late March - End April 2026)
- **Tier 4 priority**: CRITICAL (12 keywords about weight gain after Lebaran)
- **Window closes**: 2026-04-30

---

### 🍪 Instagram/Threads Cookie Injection Method (2026-03-14)
- **Method**: Automated cookie injection using Playwright CDP to restore sessions without re-login
- **Location**: `~/.openclaw/skills/instagram-threads-login/cookie-injector.js`
- **How it works**:
  1. Load saved session JSON files (`instagram_session.json`, `threads_session.json`)
  2. Connect to browser via CDP (`http://127.0.0.1:18800`)
  3. Navigate to each platform and inject cookies
  4. Reload to verify authentication state
- **Session Status**:
  - **Threads**: ✅ Complete session (9 cookies including `sessionid`, `ds_user_id`)
    - Auth persists until browser close (session cookies)
    - Full feed, profile, and interactions working
  - **Instagram**: ⚠️ Partial session (8 cookies, missing `sessionid`)
    - Only tracking/device cookies present
    - Login page still shown - requires fresh login to capture auth tokens
- **Key insight**: `sessionid` cookie is required for authentication. Without it, only tracking cookies exist.
- **Usage**: `cd ~/.openclaw/skills/instagram-threads-login && node cookie-injector.js`


### ✅ GLP-1 Monitor V6: Simplified to 16 Keywords, Single Job (2026-04-10)
- **Context**: V5's 90-keyword, 16-job architecture was overkill for engagement workflow
- **Decision**: Simplify to V6 with 16 keywords, single job, 30-40 min runtime
- **New Keywords (16)**: diet, wegovy, ozempic, mounjaro, glp-1, glp1, retatrutide, dokter gizi, turun berat badan, obesitas, gemuk, gendut, turun bb, prossi, lighthouse, halofit
- **Benefits**:
  - Faster iteration (30-40 min vs 10 hours)
  - Easier maintenance (1 file vs 15 files)
  - Simpler debugging
  - Same 48h date window, same geo enforcement
- **File**: `archive-instructions/v6-experiments/INSTRUCTIONS-v6-simple.md` (archived)
- **Generic rule**: *"Start complex, then simplify. V5's 90 keywords taught us what signals matter. V6 focuses on high-value keywords with faster turnaround."*

### ✅ GLP-1 Monitor V6: Split into 3 Batches for Better Parallelization (2026-04-10)
- **Context**: Single-job V6 worked but lacked error isolation and parallelization options
- **Decision**: Split 16 keywords into 3 batches (A: 6, B: 5, C: 5) with aggregation
- **New Architecture**:
  - Batch A (6 kw): 08:00 WIB — Brand & drug names (diet, wegovy, ozempic, mounjaro, glp-1, glp1)
  - Batch B (5 kw): 08:20 WIB — Conditions + intent (retatrutide, dokter gizi, turun berat badan, obesitas, gemuk)
  - Batch C (5 kw): 08:35 WIB — Layman + brands (gendut, turun bb, prossi, lighthouse, halofit)
  - Aggregation: 08:50 WIB — Combine all batches, generate reports
- **Benefits**:
  - Error isolation (one batch failure doesn't block others)
  - Easier debugging (smaller keyword sets per job)
  - Flexible scheduling (can adjust batch intervals)
  - Similar V5 aggregation pattern (familiar workflow)
- **Files**: `INSTRUCTIONS-v6-batch-A.md`, `INSTRUCTIONS-v6-batch-B.md`, `INSTRUCTIONS-v6-batch-C.md`, `AGGREGATIONS-V6.md`
- **Generic rule**: *"Balance simplicity with resilience. Single-job is simplest, but 3-batch offers better error handling without V5's complexity."*

### ✅ GLP-1 Monitor V5: Date Window Changed to 48h (2026-04-10)
- **Context**: April 10, 2026 automated run (V5 split architecture, 16 jobs) completed successfully
- **Finding**: High-value posts captured are predominantly from last 48h (DW prefix = ~52% of posts, but 80%+ of high-score posts)
- **Analysis**:
  - Post ID prefix distribution: DW (13 posts, recent), DV (6 posts), DU/DT/DP/DM (6 posts, older)
  - High-score posts (8-10/10): Mostly DW prefix (April 9-10, 2026)
  - Older posts (DT, DP, DM prefixes) had lower engagement relevance for immediate action
  - User analysis: 48h window captures sufficient actionable signals for engagement workflow
- **Decision**: Change date window from 7 days to 48 hours
- **Rationale**:
  - Reduces noise from older, less actionable posts
  - Focuses on fresh conversations where engagement has highest impact
  - Aligns with real-time engagement strategy (respond while conversation is hot)
  - V5 architecture (16 jobs, 90 keywords) captures enough volume that 48h window is sufficient
- **Updated Files**: MEMORY.md, all 15 INSTRUCTIONS-v5-*.md files
- **Generic rule**: *"Date windows should match engagement strategy, not just market cadence. For real-time engagement workflows, 48h window prioritizes freshness over volume. High-volume keyword coverage (90 keywords) compensates for narrower date window."*

### ✅ GLP-1 Monitor V6.1: 6 Quality Filters Added (2026-04-15)
- **Context**: Feedback from Putri Nindya after 3 days of V6 runs (2026-04-15)
- **Problem**: Reports contained duplicate URLs, old posts (>48h), irrelevant content, low-quality promotional posts
- **Decision**: Add 6 quality filters to V6 architecture (now V6.1)
- **New Filters**:
  1. **Cross-run URL deduplication**: Check `glp1-monitor/state/captured-urls.txt` before adding posts. If URL already captured (any previous run), skip it.
  2. **Publish date metric + strict 48h enforcement**: Add "Publish Date" column to all outputs. Parse post ID prefix (DM=Dec2025, DX=Apr2026, etc.) or extract from page. Posts >48h → EXCLUDE.
  3. **Exclude "penambah berat badan"**: Add negative keyword filter. Posts about weight GAIN (not loss) → EXCLUDE.
  4. **Require meaningful keyword context**: Keyword must appear in actual post content (not just comments/hashtags). Posts where keyword is absent from main text → EXCLUDE.
  5. **Minimum 100 views threshold**: For promotional/single-product posts, require ≥100 views. Posts <100 views → EXCLUDE.
  6. **Exclude natural/diet-only methods**: Posts about exercise, clean eating, intermittent fasting, drug-free approaches without medication mention → EXCLUDE.
- **Implementation**:
  - Create `glp1-monitor/state/captured-urls.txt` (append-only, one URL per line)
  - Add "Publish Date" column to TSV exports and Google Sheets
  - Add validation step in workflow: check URL against captured-urls.txt before capturing
  - Update exclusion rules in all batch instruction files
- **Updated Files**: MEMORY.md, INSTRUCTIONS-v6-batch-A.md, INSTRUCTIONS-v6-batch-B.md, INSTRUCTIONS-v6-batch-C.md, AGGREGATIONS-V6.md
- **Generic rule**: *"Quality > quantity. Six filters eliminate noise: duplicates, old posts, wrong intent, empty context, low-reach promos, and non-medication diet content. This focuses reports on actionable, fresh, medication-relevant signals."*

## Goal
Monitor GLP-1 related conversation in Indonesia (Instagram/Threads, WhatsApp, social media) and surface actionable intelligence.

## Constraints & Preferences
- Focus on Indonesia market only (not broader SEA)
- Date window: less than 48h

## Next Steps
1. Await further input or tasks.