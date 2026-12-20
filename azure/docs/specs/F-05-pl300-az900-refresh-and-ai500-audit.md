# F-05: PL-300 & AZ-900 Study Guides, Unified Crawl Refresh & AI-500 Public Coverage Audit

## 1. Introduction & Scope

This specification expands the offline certification portfolio from **28** to **30** guides by adding **PL-300** (*Microsoft Power BI Data Analyst*) and **AZ-900** (*Microsoft Azure Fundamentals*), refreshes ExamTopics discussion coverage across all `1..1567` public list pages using the unified single-state crawler (`azure/state/state.json`), and documents + fixes the legitimate public-coverage gaps identified in the **AI-500** (*Designing and Implementing Multi-Agent AI Solutions*) audit.

### AI-500 Audit Summary (Verified Read-Only)
- ExamTopics reports **107** total questions for AI-500, but gates `/exams/microsoft/ai-500/view/2/`+ behind Contributor Access / CAPTCHA (strictly out-of-scope).
- `/discussions/microsoft/{page}/` only indexes discussion threads that have **≥ 1 user comment**. On public `/exams/microsoft/ai-500/view/` page 1 (`Q1`–`Q10`), only `Q1`, `Q3`, and `Q9` expose a Discussion link — and all 3 were already present in `azure/data/ai-500.json`. Questions `Q2`, `Q4`–`Q8`, and `Q10` have 0 comments and therefore never appeared in the discussion list crawl.
- **Two legitimate gaps addressed by F-05**:
  1. **Public Page-1 `/view/` Harvesting + 2026 `.question-answer` Parsing**: `/exams/microsoft/{exam}/view/` (page 1 only, unauthenticated, `robots.txt`-allowed) displays official answers in `.question-answer` (lettered MCQs and answer-key `<img>` exhibits for HOTSPOT/DRAG DROP). Harvesting missing `(topic, question_number)` slots from page 1 captured **7** publicly answered AI-500 questions (`T1 Q2, Q4, Q5, Q6, Q7, Q8, Q10`, including 4 official answer-key exhibits) plus public page-1 cards on `AB-250`, `AB-400`, `AB-620`, `AB-650`, `AI-200`, `AI-901`, `DP-800`, `GH-100`, `GH-500`, `GH-600`, and `GH-900`.
  2. **Exhaustive `1..1567` List-Page Discovery**: AI-500 previously scanned only pages `1..260` on November 19, 2026. Running the unified crawl with `pl-300` and `az-900` (without `--stop-after-empty-pages`) scanned every public discussion list page `1..1567` once for all 28 active non-historical exams, adding **2** new AI-500 discussion threads (`T2 Q21` `430662` and `T3 Q21` `430610`) — bringing **AI-500** from `18` → **`27`** (+50%), **PL-300** to **`388`**, **AZ-900** to **`460`**, and the full 30-guide portfolio from `2,243` → **`3,243`** (+1,000 questions).

### In-Scope
- Archive official Microsoft Learn study guides:
  - `azure/references/microsoft/pl-300-study-guide.md`
  - `azure/references/microsoft/az-900-study-guide.md`
- Register **PL-300** (Tier 2 — Associate, right after `DP-800`) and **AZ-900** (Tier 4 — Beginner / Fundamentals, first before `AI-901`, `DP-900`, `AB-900`) across `crawl_fabric_discussions.py`, `backfill_missing_answers.py`, `enrich_ai_exams.py`, `sync_jsonl.py`, and `build_study_guide.py`.
- Harvest missing public page-1 `/exams/microsoft/{exam}/view/` cards with 2026 `.question-answer` parsing and spoiler-free `answer_exhibits` rendering (strictly inside `.answer-revealed`).
- Add dedicated high-precision skill-area classifiers for `pl-300` (4 official Microsoft Learn domains) and `az-900` (3 official Microsoft Learn domains), plus extended case-study company detection.
- Rebuild all 30 HTML & Markdown study guides plus `azure/guides/index.html` and ship live to GitHub Pages.

### Out-of-Scope
- Bypassing ExamTopics login/PRO/Contributor walls, CAPTCHAs, or `/exams/microsoft/{exam}/view/2/`+ gating.
- Enumerating sequential or unlinked ExamTopics discussion IDs.
- Altering historical crawled JSON datasets `azure/data/dp-600.json` or `azure/data/dp-700.json` (only their generated HTML/Markdown guides are rebuilt so `#exam-switcher-menu` lists `PL-300` and `AZ-900`).

---

## 2. Requirements & Traceability

### Business Rules
- **BR-01 (Polite, Sanctioned Crawling & Historical Preservation)**: Respect `examtopics.com/robots.txt`, enforce bounded concurrency (`<= 3`), jittered request delays, retry transient HTTP/empty soft-block pages with backoff, never fetch `/view/2/`+ or disallowed paths, and leave `dp-600.{json,jsonl}` and `dp-700.{json,jsonl}` untouched.
- **BR-02 (Spoiler-Free Offline Self-Containment)**: Every downloaded stem exhibit, choice image, and `answer_exhibits` image MUST resolve offline via `../assets/exhibits/{exam}/...` (`size > 0`), and `answer_exhibits` MUST remain hidden inside `.answer-revealed` until the learner explicitly reveals the answer.
- **BR-03 (4-Tier Portfolio Ordering & JSON/JSONL Parity)**: `guides/index.html` and `#exam-switcher-menu` MUST order all 30 guides strictly as `Expert` → `Associate / Intermediate` (`PL-300` after `DP-800`) → `GitHub` → `Beginner / Fundamentals` (`AZ-900` before `AI-901`, `DP-900`, `AB-900`), and every `data/{exam}.json` MUST match `data/{exam}.jsonl`.

### Functional Requirements
- **FR-CRL-008 (Public Page-1 `/view/` 2026 `.question-answer` & `answer_exhibits` Harvesting)**: `Crawler` MUST parse 2026 `.question-answer` markup (official `Correct Answer:` letters, `"Community vote currently supports Answer ..."` tallies, and `.question-answer img` answer-key exhibits) on public page 1 of `/exams/microsoft/{exam}/view/` (unless `--skip-view-page-1` is passed), download answer-key images into `assets/exhibits/{exam}/{qid}_ans_{idx}{ext}`, reuse parsed cards in `_fetch_exam_view_enrichment()`, and append missing `(topic, question_number)` slots without overwriting discussion-crawled records. `_crawl_list_page()` MUST also treat HTTP `200` responses with `0` discussion links and no page indicator as retryable soft errors rather than marking the page completed.
- **FR-DAT-005 (PL-300 & AZ-900 Skill-Area Classifiers, Case-Study Detection & Backfill Guard)**: `enrich_ai_exams.py` MUST provide dedicated weighted classifiers for `pl-300` (4 domains: *Prepare the data*, *Model the data*, *Visualize and analyze the data*, *Manage and secure Power BI*) and `az-900` (3 domains: *Describe cloud concepts*, *Describe Azure architecture and services*, *Describe Azure management and governance*), recognize additional Microsoft case-study companies (`Tailwind Traders`, `Proseware`, `Adventure Works`, `Alpine Ski House`, `Humongous Insurance`, `Woodgrove Bank`, `Margie's Travel`), and skip overwriting populated `most_voted_answer` on non-MCQ records carrying `answer_exhibits`. `backfill_missing_answers.py` MUST exclude non-MCQ records with `answer_exhibits` and empty `comments` from `--reprocess` clearing.
- **FR-BLD-005 (30-Exam Catalog & Spoiler-Free `answer_exhibits` Rendering)**: `build_study_guide.py` MUST register `pl-300` (`data-analyst-associate`) and `az-900` (`azure-fundamentals`) across `EXAM_CATALOG`, `EXAM_TITLES`, `EXAM_REGISTRATION_URLS`, `SKILL_AREA_LABELS`, and `TOPIC_LABELS`, render `answer_exhibits` strictly inside `<div class="answer-revealed">` (labeled `Official answer key` with `Official ExamTopics key` badge when `confidence == "official_view_key"`) with `<dialog>` zoom support, and emit `**Answer exhibits**` in Markdown immediately after `**Most voted:**`.

---

## 3. Architecture & Data Flow

```mermaid
flowchart TD
    State["azure/state/state.json\n(list_pages_completed_by_exam)"] --> Discover["Single-Pass Discovery\n/discussions/microsoft/1..1567/"]
    View["Public Page 1 ONLY\n/exams/microsoft/{exam}/view/"] --> ParseView["2026 .question-answer Parser\n+ answer_exhibits downloader"]
    Discover --> Crawl["Polite Async Discussion Crawler\n(new + pl-300 + az-900 + ai-500)"]
    ParseView --> Enrich["Enrich matching discussion slots\n+ harvest missing page-1 slots"]
    Crawl --> Enrich
    Enrich --> Data["azure/data/{exam}.{json,jsonl}\n+ azure/assets/exhibits/{exam}/"]
    Data --> Post["backfill_missing_answers.py (preserves answer_exhibits)\n+ enrich_ai_exams.py (PL-300/AZ-900 classifiers)\n+ sync_jsonl.py"]
    Post --> Build["build_study_guide.py\n(30 HTML/MD guides + spoiler-free answer_exhibits)"]
    Build --> Hub["azure/guides/index.html (4 Tiers, 30 Cards)\n-> GitHub Pages"]
```

---

## 4. Acceptance Criteria (`AC-*`)

- **AC-01 (`FR-CRL-008`, `BR-01`)**: `_parse_exam_view_html()` extracts 2026 `.question-answer` official MCQ answers and separates HOTSPOT/DRAG DROP `.question-answer img` exhibits into `answer_exhibits` without polluting `exhibits`; `harvest_public_view_cards()` only adds missing `(topic, question_number)` slots and never overwrites discussion-crawled records.
- **AC-02 (`FR-DAT-005`, `BR-03`)**: `pl-300` (4 official skill areas) and `az-900` (3 official skill areas) are registered across crawler, backfill, enrichment, sync, and builder; `backfill_missing_answers.py --reprocess --loose --apply` preserves `most_voted_answer` on non-MCQ `answer_exhibits` items with empty comments; `JSON == JSONL` parity holds across all exams; `dp-600.{json,jsonl}` and `dp-700.{json,jsonl}` have zero diff.
- **AC-03 (`FR-BLD-005`, `BR-02`, `BR-03`)**: `guides/index.html` displays all 30 certification cards in strict 4-tier order (`PL-300` in Tier 2 after `DP-800`, `AZ-900` first in Tier 4, `AI-500` in Tier 1 with expanded count) with valid non-nested official Microsoft Learn registration links; `answer_exhibits` appear strictly inside `<div class="answer-revealed">` (never before `.answer-shell`) in HTML and under `**Most voted:**` in Markdown.
- **AC-04 (`BR-02`, `BR-03`)**: All Python scripts pass `ast.parse`, all unit tests pass under `python3 -Werror -m unittest`, every generated HTML file has 0 duplicate IDs, 0 external font/CDN URLs, 100% existing local exhibits (`size > 0`), and inline scripts pass `node --check`.
- **AC-05 (Live Deployment)**: PR is merged to `main`, GitHub Pages build succeeds, and live browser verification on `https://khangnghiem.github.io/exams/azure/guides/index.html` confirms `PL-300`, `AZ-900`, and expanded `AI-500` render properly with `naturalWidth > 0` exhibits and 0 console errors.
