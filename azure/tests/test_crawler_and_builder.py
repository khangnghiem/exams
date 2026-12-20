import asyncio
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

REPO_AZURE = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_AZURE / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import crawl_fabric_discussions as crawler_mod  # noqa: E402
import build_study_guide as builder_mod  # noqa: E402
import backfill_missing_answers as backfill_mod  # noqa: E402
import sync_jsonl  # noqa: E402


LIST_PAGE_HTML_ABSOLUTE = """
<html><body>
<span class="discussion-list-page-indicator">Page <strong>1</strong> of <strong>1556</strong></span>
<a href="https://www.examtopics.com/discussions/microsoft/view/435372-exam-ai-103-topic-1-question-172-discussion/">
  Exam AI-103 topic 1 question 172 discussion
</a>
<a href="https://www.examtopics.com/discussions/microsoft/view/404563-exam-ai-300-topic-2-question-15-discussion/">
  Exam AI-300 topic 2 question 15 discussion
</a>
<a href="/discussions/microsoft/view/430659-exam-ai-500-topic-1-question-3-discussion/">
  Exam AI-500 topic 1 question 3 discussion
</a>
</body></html>
"""

DISCUSSION_2026_MCQ_HTML = """
<html><body>
<div class="discussion-header-container">
  <div class="question-body mt-3 pt-3 border-top" data-id="825909">
    <p class="card-text">
      You are building a multi-agent workflow in Microsoft Foundry.<br/>
      Which two components should you configure? Each correct answer presents part of the solution.<br/>
      <br/>A.\r\n\t\t\t\t\tPrompt Shields<br/>
      <br/>B.\r\n\t\t\t\t\tModel Context Protocol (MCP) tool<br/>
      <br/>C.\r\n\t\t\t\t\tAzure Bastion<br/>
      <br/>D.\r\n\t\t\t\t\tFoundry IQ knowledge store<br/>
    </p>
    <a class="btn btn-primary" href="https://www.examtopics.com/exams/microsoft/ai-500/view/">Show Suggested Answer</a>
  </div>
</div>
<div class="comment-container" data-comment-id="101">
  <h5 class="comment-username">alice</h5>
  <span class="badge">Highly Voted</span>
  <span class="badge">Selected Answer: BD</span>
  <div class="comment-content">B and D are required for MCP tools and Foundry IQ grounding.</div>
  <span class="upvote-count">5 times</span>
</div>
<div class="comment-container" data-comment-id="102">
  <h5 class="comment-username">bob</h5>
  <span class="badge">Most Recent</span>
  <span class="badge">Selected Answer: B, D</span>
  <div class="comment-content">Agree with BD.</div>
  <span class="upvote-count">1 time</span>
</div>
<div class="comment-container" data-comment-id="103">
  <h5 class="comment-username">carol</h5>
  <span class="badge">Selected Answer: AB</span>
  <div class="comment-content">Maybe A and B?</div>
  <span class="upvote-count">0 times</span>
</div>
</body></html>
"""

DISCUSSION_2026_TEXT_ANSWER_ONLY_HTML = """
<html><body>
<div class="question-body mt-3 pt-3 border-top" data-id="825909">
  <p class="card-text">
    You have a multimodal generative model. Does this meet the goal?<br/>
    <br/>A.\r\n\t\t\t\t\tYes<br/>
    <br/>B.\r\n\t\t\t\t\tNo<br/>
  </p>
</div>
<div class="comment-container" data-comment-id="201">
  <h5 class="comment-username">CRdumps</h5>
  <div class="comment-content">The answer is B: No. Prompt Shields detect injection attempts.</div>
  <span class="upvote-count">3 times</span>
</div>
</body></html>
"""


class Crawler2026MarkupTests(unittest.TestCase):
    def test_absolute_and_relative_discussion_urls_parsed_for_ai_exams(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            c = crawler_mod.Crawler(
                output_dir=Path(tmp),
                exams={"ai-103", "ai-300", "ai-500"},
            )
            c._fetch = AsyncMock(return_value=LIST_PAGE_HTML_ABSOLUTE)  # type: ignore[method-assign]
            found, last_page = asyncio.run(c._crawl_list_page(1))
            self.assertEqual(last_page, 1556)
            self.assertEqual(len(found["ai-103"]), 1)
            self.assertEqual(len(found["ai-300"]), 1)
            self.assertEqual(len(found["ai-500"]), 1)
            # Stored path MUST be relative (/discussions/...) so BASE_URL + path is valid
            self.assertEqual(
                found["ai-103"][0]["path"],
                "/discussions/microsoft/view/435372-exam-ai-103-topic-1-question-172-discussion/",
            )

    def test_discover_urls_stops_cleanly_on_404_or_empty_streak(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            c = crawler_mod.Crawler(
                output_dir=Path(tmp),
                exams={"ai-103"},
                stop_after_empty_pages=2,
            )

            async def fake_list_page(page: int):
                if page == 1:
                    return (
                        {
                            "ai-103": [
                                {
                                    "id": "435372",
                                    "exam": "ai-103",
                                    "topic": 1,
                                    "qnum": 172,
                                    "path": "/discussions/microsoft/view/435372-exam-ai-103-topic-1-question-172-discussion/",
                                    "title": "Q172",
                                }
                            ]
                        },
                        100,
                    )
                return ({"ai-103": []}, 100)

            c._crawl_list_page = fake_list_page  # type: ignore[method-assign]
            total = asyncio.run(c.discover_urls())
            self.assertEqual(total, 1)
            # Stopped after page 1 + 2 empty pages = 3 pages instead of scanning all 100
            self.assertEqual(len(c.state["list_pages_completed"]), 3)

    def test_parse_2026_inline_mcq_placeholder_qid_and_voter_badges(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            c = crawler_mod.Crawler(output_dir=Path(tmp), exams={"ai-500"})
            meta = {"id": "430661", "exam": "ai-500", "topic": 2, "qnum": 20, "path": "/x/"}
            q = c._parse_discussion_html(DISCUSSION_2026_MCQ_HTML, "https://www.examtopics.com/x/", meta)
            # Static placeholder 825909 must fall back to unique discussion_id
            self.assertEqual(q.question_id, "430661")
            # Inline choices A-D extracted and stripped from question_text
            self.assertEqual([ch.letter for ch in q.choices], ["A", "B", "C", "D"])
            self.assertEqual(q.choices[1].text, "Model Context Protocol (MCP) tool")
            self.assertNotIn("Azure Bastion", q.question_text)
            # Upvotes parsed from "5 times" / "1 time"
            self.assertEqual(q.comments[0].upvotes, 5)
            self.assertEqual(q.comments[1].upvotes, 1)
            self.assertEqual(q.comments[0].selected_answer, "BD")
            self.assertEqual(q.comments[1].selected_answer, "BD")
            # Consensus resolved to BD -> correct_answers == ["B", "D"], question_type == "multiple"
            self.assertEqual(q.most_voted_answer, "BD")
            self.assertEqual(q.correct_answers, ["B", "D"])
            self.assertEqual(q.question_type, "multiple")
            self.assertTrue(q.choices[1].correct)
            self.assertTrue(q.choices[3].correct)
            self.assertFalse(q.choices[0].correct)

    def test_parse_2026_mcq_with_comment_text_answer_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            c = crawler_mod.Crawler(output_dir=Path(tmp), exams={"ai-103"})
            meta = {"id": "412457", "exam": "ai-103", "topic": 1, "qnum": 25, "path": "/y/"}
            q = c._parse_discussion_html(
                DISCUSSION_2026_TEXT_ANSWER_ONLY_HTML,
                "https://www.examtopics.com/y/",
                meta,
            )
            self.assertEqual([ch.letter for ch in q.choices], ["A", "B"])
            self.assertEqual(q.most_voted_answer, "B")
            self.assertEqual(q.correct_answers, ["B"])
            self.assertEqual(q.question_type, "single")

            # Guard against false positive on lowercase article "a" ("The answer is a service...")
            prose_html = DISCUSSION_2026_TEXT_ANSWER_ONLY_HTML.replace(
                "The answer is B: No. Prompt Shields detect injection attempts.",
                "The answer is a tough call depending on workload.",
            )
            q_false = c._parse_discussion_html(prose_html, "https://www.examtopics.com/z/", meta)
            self.assertIsNone(q_false.most_voted_answer)
            self.assertEqual(q_false.correct_answers, [])

    def test_parse_div_badge_warning_selected_answer(self) -> None:
        html_div_badge = """
        <html><body>
        <div class="question-body" data-id="825909">
          <p class="card-text">
            What should you recommend?<br/>
            <br/>A.\r\n\tEnable RBAC.<br/>
            <br/>B.\r\n\tDisable key auth.<br/>
            <br/>C.\r\n\tAdd a connection to the Azure AI Search resource.<br/>
          </p>
        </div>
        <div class="media comment-container" data-comment-id="1766337">
          <h5 class="comment-username">RICHARDALEX007</h5>
          <span class="badge badge-primary">Most Recent</span>
          <div class="badge badge-warning mt-0.5">
            Selected Answer: <span><strong>C</strong></span>
          </div>
          <div class="comment-content">A project connection centralizes credentials.</div>
          <span class="upvote-count">3 times</span>
        </div>
        </body></html>
        """
        with tempfile.TemporaryDirectory() as tmp:
            c = crawler_mod.Crawler(output_dir=Path(tmp), exams={"ai-103"})
            meta = {"id": "412435", "exam": "ai-103", "topic": 1, "qnum": 3, "path": "/q3/"}
            q = c._parse_discussion_html(html_div_badge, "https://www.examtopics.com/q3/", meta)
            self.assertEqual(q.comments[0].selected_answer, "C")
            self.assertEqual(q.most_voted_answer, "C")
            self.assertEqual(q.correct_answers, ["C"])

    def test_consolidate_deduplicates_same_topic_and_qnum(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            c = crawler_mod.Crawler(output_dir=out, exams={"ai-103"})
            recs = [
                {
                    "discussion_id": "400001",
                    "exam": "ai-103",
                    "topic": 1,
                    "question_number": 5,
                    "question_id": "400001",
                    "question_text": "Stem",
                    "choices": [],
                    "correct_answers": [],
                    "most_voted_answer": None,
                    "comments": [{"comment_id": "1", "text": "x", "upvotes": 0}],
                },
                {
                    "discussion_id": "400099",
                    "exam": "ai-103",
                    "topic": 1,
                    "question_number": 5,
                    "question_id": "400099",
                    "question_text": "Stem",
                    "choices": [],
                    "correct_answers": ["A"],
                    "most_voted_answer": "A",
                    "comments": [
                        {"comment_id": "2", "text": "A", "upvotes": 3},
                        {"comment_id": "3", "text": "Agree A", "upvotes": 1},
                    ],
                },
            ]
            c.consolidate_json(results={"ai-103": recs})
            saved = json.loads((out / "ai-103.json").read_text(encoding="utf-8"))
            self.assertEqual(len(saved), 1)
            self.assertEqual(saved[0]["discussion_id"], "400099")


class StudyGuideBuilderTests(unittest.TestCase):
    def test_topic_labels_defined_for_ai_103_300_500(self) -> None:
        for exam in ("ai-103", "ai-300", "ai-500"):
            self.assertIn(exam, builder_mod.TOPIC_LABELS)
            self.assertTrue(len(builder_mod.TOPIC_LABELS[exam]) >= 1)

    def test_study_guide_titles_include_full_exam_names(self) -> None:
        expected = {
            "dp-600": "DP-600 Implementing Analytics Solutions Using Microsoft Fabric Study Guide",
            "dp-700": "DP-700 Implementing Data Engineering Solutions Using Microsoft Fabric Study Guide",
            "dp-800": "DP-800 Developing AI-Enabled Database Solutions Study Guide",
            "ai-103": "AI-103 Developing AI Apps and Agents on Azure Study Guide",
            "ai-300": "AI-300 Operationalizing Machine Learning and Generative AI Solutions Study Guide",
            "ai-500": "AI-500 Designing and Implementing Multi-Agent AI Solutions Study Guide",
        }
        for exam in builder_mod.TOPIC_LABELS:
            self.assertIn(exam, builder_mod.EXAM_TITLES)
        for exam, title in expected.items():
            self.assertEqual(builder_mod.format_study_guide_title(exam), title)
            html_doc = builder_mod.build_html(exam, [])
            self.assertIn(f"<title>{title}</title>", html_doc)
            self.assertIn(f"<h1>{title}</h1>", html_doc)
            md_doc = builder_mod.build_markdown(exam, [])
            self.assertTrue(md_doc.startswith(f"# {title}\n"))
        self.assertEqual(builder_mod.format_study_guide_title("az-104"), "AZ-104 Study Guide")

    def test_code_exhibit_renders_html_fallback_not_empty(self) -> None:
        ex = {"kind": "code", "html": "<pre><code>print('hello foundry')</code></pre>", "language": "python"}
        rendered_html = builder_mod.render_exhibit(ex, 0, "Q1.1")
        self.assertIn("print(&#x27;hello foundry&#x27;)", rendered_html)
        md = builder_mod.build_markdown(
            "ai-103",
            [
                {
                    "exam": "ai-103",
                    "topic": 1,
                    "question_number": 1,
                    "question_id": "1",
                    "question_text": "Complete the code.",
                    "question_type": "hotspot",
                    "exhibits": [ex],
                    "choices": [],
                    "correct_answers": [],
                    "most_voted_answer": "print('hello foundry')",
                    "comments": [],
                }
            ],
        )
        self.assertIn("print('hello foundry')", md)

    def test_multiselect_checkbox_inferred_from_prompt_even_without_answer(self) -> None:
        q = {
            "exam": "ai-500",
            "topic": 2,
            "question_number": 7,
            "question_id": "500007",
            "question_text": "You need to configure security. Which two actions should you perform? Each correct answer presents part of the solution.",
            "question_type": "multiple",
            "choices": [
                {"letter": "A", "text": "Action 1", "correct": False, "text_html": "Action 1"},
                {"letter": "B", "text": "Action 2", "correct": False, "text_html": "Action 2"},
                {"letter": "C", "text": "Action 3", "correct": False, "text_html": "Action 3"},
            ],
            "correct_answers": [],
            "most_voted_answer": None,
            "comments": [],
        }
        rendered = builder_mod.render_question_html(q)
        self.assertIn('data-multiple="true"', rendered)
        self.assertIn('type="checkbox"', rendered)
        self.assertNotIn("Action 1<br>Action 1", rendered)

        # Single-answer tuple question ("Which three columns...") with 1 correct choice stays radio
        q_single_tuple = {
            **q,
            "question_type": "single",
            "question_text": "Which three columns should you include in DimProduct?",
            "choices": [
                {"letter": "A", "text": "Col1, Col2, and Col3", "correct": True, "text_html": "Col1, Col2, and Col3"},
                {"letter": "B", "text": "Col1, Col2, and Col4", "correct": False, "text_html": "Col1, Col2, and Col4"},
            ],
            "correct_answers": ["A"],
        }
        rendered_single = builder_mod.render_question_html(q_single_tuple)
        self.assertIn('data-multiple="false"', rendered_single)
        self.assertIn('type="radio"', rendered_single)

    def test_hotspot_js_surfaces_community_answer_when_available(self) -> None:
        html_doc = builder_mod.build_html(
            "ai-300",
            [
                {
                    "exam": "ai-300",
                    "topic": 2,
                    "question_number": 15,
                    "question_id": "404563",
                    "question_text": "HOTSPOT\nComplete the SDK v2 snippet.",
                    "question_type": "hotspot",
                    "exhibits": [],
                    "choices": [],
                    "correct_answers": [],
                    "most_voted_answer": "Path: wasbs | Type: URI_FOLDER",
                    "comments": [],
                }
            ],
        )
        self.assertIn("data-most-voted=\"Path: wasbs | Type: URI_FOLDER\"", html_doc)
        # Verify JS branch checks mostVoted for hotspot too
        self.assertRegex(html_doc, r"q\.dataset\.qtype === 'hotspot'[\s\S]{0,450}mostVoted")
        # Ensure hotspot reveal status does not duplicate the full answer string verbatim
        self.assertNotIn("Community answer: ${mostVoted}", html_doc)

    def test_hotspot_rendering_unescapes_entities_dedupes_badges_and_sorts_comments(self) -> None:
        q = {
            "exam": "ai-103",
            "topic": 1,
            "question_number": 1,
            "question_id": "412433",
            "question_text": "HOTSPOT\nCase Study\nOverview\nContoso uses Foundry.\nYou need to configure the model deployment.\nWhat should you configure?",
            "question_type": "hotspot",
            "exhibits": [{"kind": "code", "code": "client.deployments.create()", "language": "python"}],
            "choices": [],
            "correct_answers": [],
            "most_voted_answer": "Deployment type: Standard\nVersion update policy: &quot;Opt out&quot;",
            "comments": [
                {"comment_id": "1", "author": "recent_user", "upvotes": 1, "badges": ["Most Recent"], "text": "Standard"},
                {"comment_id": "2", "author": "top_voter", "upvotes": 11, "badges": ["Highly Voted"], "text": "&quot;remain in EU&quot; -> Standard"},
            ],
        }
        rendered = builder_mod.render_question_html(q)
        # No double-escaped HTML entities
        self.assertNotIn("&amp;quot;", rendered)
        # Structured <dl class="answer-pairs"> card without .answer-missing or redundant Correct answer column
        self.assertIn('class="answer-grid answer-grid-single"', rendered)
        self.assertIn('<dl class="answer-pairs">', rendered)
        self.assertIn("<dt>Deployment type</dt><dd>Standard</dd>", rendered)
        self.assertNotIn("answer-missing", rendered)
        self.assertNotIn(">Correct answer<", rendered)
        self.assertNotIn(">Official / Consensus key<", rendered)
        # Scrollable code exhibit has tabindex="0" and region role
        self.assertIn('role="region"', rendered)
        self.assertIn('tabindex="0"', rendered)
        # Badges deduplicated ("Hotspot" appears once, not twice)
        self.assertEqual(rendered.count('<span class="q-badge">Hotspot</span>'), 1)
        self.assertEqual(rendered.count('<span class="q-badge">Case study</span>'), 1)
        # Highly Voted 11-upvote comment sorted ahead of 1-upvote Most Recent comment
        self.assertLess(rendered.index("top_voter"), rendered.index("recent_user"))
        # Standalone 2026 case-study heading styled
        self.assertIn('<span class="section-title">Overview</span>', rendered)

        md = builder_mod.build_markdown("ai-103", [q])
        self.assertNotIn("&quot;", md)
        self.assertIn("- Deployment type: Standard", md)
        self.assertLess(md.index("top_voter"), md.index("recent_user"))


class ReadabilityEngineTests(unittest.TestCase):
    def test_strip_case_study_boilerplate_removes_pearson_instructions_only(self) -> None:
        q12_data = json.loads((REPO_AZURE / "data" / "ai-103.json").read_text(encoding="utf-8"))
        q12 = next(q for q in q12_data if q["topic"] == 1 and q["question_number"] == 2)
        stripped = builder_mod.strip_case_study_boilerplate(q12["question_text"])
        self.assertNotIn("Case studies are not timed separately", stripped)
        self.assertNotIn("select the “Question” button to return to the question", stripped)
        self.assertIn("Contoso, Ltd is a multinational retail company", stripped)
        self.assertIn("Security and Compliance Requirements", stripped)

    def test_split_question_text_handles_case_studies_and_short_stems_accurately(self) -> None:
        # AI-500 Q1.3 previously leaked 1,909 chars ("When testing Claim Approval...") into prompt
        ai500 = json.loads((REPO_AZURE / "data" / "ai-500.json").read_text(encoding="utf-8"))
        q13 = next(q for q in ai500 if q["topic"] == 1 and q["question_number"] == 3)
        _, preamble_500, prompt_500 = builder_mod.split_question_text(q13["question_text"])
        self.assertIn("When testing Claim Approval", preamble_500)
        self.assertLess(len(prompt_500), 300)
        self.assertIn("You need to implement the business rule for Claim Approval", prompt_500)

        # DP-700 Q2.22 previously leaked 1,478 chars ("When the authors have new book releases...")
        dp700 = json.loads((REPO_AZURE / "data" / "dp-700.json").read_text(encoding="utf-8"))
        q222 = next(q for q in dp700 if q["topic"] == 2 and q["question_number"] == 22)
        _, preamble_700, prompt_700 = builder_mod.split_question_text(q222["question_text"])
        self.assertIn("When the authors have new book releases", preamble_700)
        self.assertLess(len(prompt_700), 350)

        # Short non-case-study question (AI-103 Q1.5, 796 chars) stays unified (no 1-sentence preamble box)
        ai103 = json.loads((REPO_AZURE / "data" / "ai-103.json").read_text(encoding="utf-8"))
        q15 = next(q for q in ai103 if q["topic"] == 1 and q["question_number"] == 5)
        labels_15, preamble_15, prompt_15 = builder_mod.split_question_text(q15["question_text"])
        self.assertIn("Drag drop", labels_15)
        self.assertEqual(preamble_15, "")
        self.assertIn("procurement documents", prompt_15)

    def test_parse_case_study_sections_and_auto_relevance_on_ai_103_q1_2(self) -> None:
        ai103 = json.loads((REPO_AZURE / "data" / "ai-103.json").read_text(encoding="utf-8"))
        q12 = next(q for q in ai103 if q["topic"] == 1 and q["question_number"] == 2)
        _, preamble, prompt = builder_mod.split_question_text(q12["question_text"])
        sections = builder_mod.parse_case_study_sections(preamble, prompt=prompt)
        titles = [s["title"] for s in sections]
        self.assertGreaterEqual(len(sections), 4)
        self.assertTrue(any("Overview" in t for t in titles))
        self.assertTrue(any("Existing Environment" in t for t in titles))
        self.assertTrue(any("Security and Compliance" in t or "Requirements" in t for t in titles))
        relevant_titles = [s["title"] for s in sections if s.get("relevant")]
        self.assertTrue(
            any("Security" in t for t in relevant_titles),
            f"Expected Security section to be marked relevant, got {relevant_titles}",
        )

    def test_smart_stem_formatting_lists_code_solution_and_notes(self) -> None:
        raw = (
            "Your service calls project_client.telemetry.get_connection_string() with enable_recording=False.\n"
            "The solution must meet the following requirements:\n"
            "Include a pipeline named Pipeline1 for standalone PDFs.\n"
            "Secrets must NOT be stored in span attributes.\n"
            "You need to implement controls to mitigate the risk.\n"
            "Solution: You configure prompt shields for indirect attacks.\n"
            "Does this meet the goal?\n"
            "To answer, select the appropriate options in the answer area.\n"
            "NOTE: Each correct selection is worth one point."
        )
        formatted = builder_mod.format_stem_html(raw)
        self.assertIn("<ul", formatted)
        self.assertIn("<li>Include a pipeline named", formatted)
        self.assertIn("<code>project_client.telemetry.get_connection_string()</code>", formatted)
        self.assertIn("<code>enable_recording=False</code>", formatted)
        self.assertIn('class="proposed-solution"', formatted)
        self.assertIn('class="exam-instruction-note"', formatted)


class AIExamEnrichmentTests(unittest.TestCase):
    def test_ai_exams_enriched_skill_areas_entities_and_non_mcq_backfill(self) -> None:
        import enrich_ai_exams  # type: ignore

        enriched_slugs = [
            item["slug"]
            for item in builder_mod.EXAM_CATALOG
            if item["slug"] not in ("dp-600", "dp-700")
            and (REPO_AZURE / "data" / f"{item['slug']}.json").exists()
        ]
        self.assertGreaterEqual(len(enriched_slugs), 20)
        for exam in enriched_slugs:
            data = json.loads((REPO_AZURE / "data" / f"{exam}.json").read_text(encoding="utf-8"))
            jsonl_lines = [
                json.loads(line)
                for line in (REPO_AZURE / "data" / f"{exam}.jsonl").read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            self.assertEqual(data, jsonl_lines, f"{exam} JSON and JSONL out of sync")

            for q in data:
                self.assertIn("skill_area", q)
                self.assertIn("skill_area_label", q)
                if q.get("choices"):
                    self.assertTrue(
                        q.get("correct_answers"),
                        f"Missing MCQ correct_answers in {exam} Q{q['topic']}.{q['question_number']}",
                    )
                mv = str(q.get("most_voted_answer") or "")
                self.assertNotIn("&quot;", mv, f"Unescaped &quot; in {exam} Q{q['topic']}.{q['question_number']}")
                self.assertNotIn("&gt;", mv, f"Unescaped &gt; in {exam} Q{q['topic']}.{q['question_number']}")

        # All 5 official Microsoft Learn AI-103 skill areas and all 3 DP-800 skill areas must be populated
        ai103 = json.loads((REPO_AZURE / "data" / "ai-103.json").read_text(encoding="utf-8"))
        self.assertEqual({q["skill_area"] for q in ai103}, {1, 2, 3, 4, 5})
        self.assertEqual(len(enrich_ai_exams.AI_103_SKILL_AREAS), 5)

        dp800 = json.loads((REPO_AZURE / "data" / "dp-800.json").read_text(encoding="utf-8"))
        self.assertEqual({q["skill_area"] for q in dp800}, {1, 2, 3})
        self.assertEqual(sum(1 for q in dp800 if not q.get("choices") and not q.get("most_voted_answer")), 0)
        self.assertEqual(sum(1 for q in dp800 if q.get("choices") and not q.get("correct_answers")), 0)

        # Missing non-MCQ answers across AI-103/300/500 reduced from 55 to <= 1 (meta-chatter rejected)
        missing_total = 0
        for exam in ("ai-103", "ai-300", "ai-500"):
            data = json.loads((REPO_AZURE / "data" / f"{exam}.json").read_text(encoding="utf-8"))
            missing_total += sum(1 for q in data if not q.get("choices") and not q.get("most_voted_answer"))
        self.assertLessEqual(missing_total, 1)

        # Q1.174 ("found in exam today") must NOT be promoted as a fake answer
        q174 = next(q for q in ai103 if q["question_number"] == 174)
        self.assertIsNone(q174.get("most_voted_answer"))


class StudyAppV2Tests(unittest.TestCase):
    def test_case_study_html_prompt_first_accordion_relevant_open_and_sibling_jumper(self) -> None:
        import re

        ai103 = json.loads((REPO_AZURE / "data" / "ai-103.json").read_text(encoding="utf-8"))
        subset = [q for q in ai103 if q["question_number"] in (1, 2)]
        html_doc = builder_mod.build_html("ai-103", subset)

        # Prompt-first DOM order inside Q1.2: prompt-card comes BEFORE case-study-panel
        q12_start = html_doc.index('data-label="Q1.2"')
        q12_html = html_doc[q12_start:]
        self.assertIn("is-case-study", html_doc[: q12_start + 120])
        self.assertLess(q12_html.index('class="prompt-card"'), q12_html.index('class="case-study-panel"'))

        # Structured <details class="cs-section"> without heading tags inside <summary>
        self.assertIn('class="cs-section', q12_html)
        for summary_inner in re.findall(r"<summary[^>]*>([\s\S]*?)</summary>", q12_html):
            self.assertIsNone(re.search(r"<h[1-6]\b", summary_inner, flags=re.IGNORECASE))

        # Security and Compliance Requirements auto-opened & badged Relevant
        self.assertRegex(
            q12_html,
            r'<details[^>]*class="cs-section[^"]*relevant"[^>]*open[^>]*>[\s\S]{0,260}Security and Compliance Requirements',
        )
        # Sibling jumper bar & Expand/Collapse all control
        self.assertIn("cs-jumper", q12_html)
        self.assertIn("Contoso, Ltd", q12_html)
        self.assertIn("cs-toggle-all", q12_html)

    def test_vote_distribution_contested_badge_sorted_comments_and_thread_link(self) -> None:
        q_contested = {
            "exam": "ai-103",
            "topic": 1,
            "question_number": 14,
            "question_id": "412446",
            "question_text": "Which parameter should you set?",
            "question_type": "single",
            "skill_area": 2,
            "skill_area_label": "Implement generative AI and agentic solutions",
            "choices": [
                {"letter": "A", "text": "Choice A", "correct": True, "text_html": "Choice A"},
                {"letter": "D", "text": "Choice D", "correct": False, "text_html": "Choice D"},
            ],
            "correct_answers": ["A"],
            "most_voted_answer": "A",
            "voted_answers_tally": [
                {"voted_answers": "A", "vote_count": 14, "is_most_voted": True},
                {"voted_answers": "D", "vote_count": 12, "is_most_voted": False},
            ],
            "url": "https://www.examtopics.com/discussions/microsoft/view/412446-test/",
            "comments": [
                {"comment_id": "1", "author": "low1", "upvotes": 1, "badges": [], "text": "First posted"},
                {"comment_id": "2", "author": "low2", "upvotes": 0, "badges": [], "text": "Second posted"},
                {"comment_id": "3", "author": "low3", "upvotes": 2, "badges": [], "text": "Third posted"},
                {"comment_id": "4", "author": "top_expert", "upvotes": 15, "badges": ["Highly Voted"], "text": "Best explanation"},
            ],
        }
        rendered = builder_mod.render_question_html(q_contested)
        self.assertIn("contested-badge", rendered)
        self.assertIn("vote-bars", rendered)
        # Highest-upvoted comment (top_expert, 15 upvotes) must appear BEFORE low1
        self.assertLess(rendered.index("top_expert"), rendered.index("low1"))
        self.assertIn("comments-more", rendered)
        self.assertIn("https://www.examtopics.com/discussions/microsoft/view/412446-test/", rendered)

        # Non-MCQ with community_note: Most voted card NOT marked answer-missing, shows Community note badge
        q_note = {
            "exam": "ai-300",
            "topic": 2,
            "question_number": 31,
            "question_id": "424434",
            "question_text": "HOTSPOT\nComplete the snippet.",
            "question_type": "hotspot",
            "choices": [],
            "correct_answers": [],
            "most_voted_answer": '1. Container_name="data1" | 2. Credentials=SaSTokenConfiguration',
            "_backfill_source": {"confidence": "community_note", "upvotes": 1},
            "comments": [],
        }
        rendered_note = builder_mod.render_question_html(q_note)
        self.assertIn("Community note", rendered_note)
        self.assertNotIn("&amp;quot;", rendered_note)

    def test_exhibit_lightbox_dialog_and_non_mcq_self_grading(self) -> None:
        import re

        q_hotspot = {
            "exam": "ai-103",
            "topic": 1,
            "question_number": 66,
            "question_id": "421512",
            "question_text": "HOTSPOT\nComplete the Python video code.",
            "question_type": "hotspot",
            "exhibits": [
                {
                    "kind": "image",
                    "src": "assets/exhibits/ai-103/421512_0.png",
                    "local_path": "assets/exhibits/ai-103/421512_0.png",
                    "alt": "Video code exhibit",
                    "original_url": "https://img.examtopics.com/ai-103/img.png",
                }
            ],
            "choices": [],
            "correct_answers": [],
            "most_voted_answer": "create and retrieve",
            "comments": [],
        }
        html_doc = builder_mod.build_html("ai-103", [q_hotspot])
        # Native <dialog closedby="any"> without redundant role="dialog" or aria-modal
        m_dlg = re.search(r'<dialog[^>]*id="exhibit-lightbox"[^>]*>', html_doc)
        self.assertIsNotNone(m_dlg)
        dlg_tag = m_dlg.group(0)
        self.assertIn('closedby="any"', dlg_tag)
        self.assertNotIn('role="dialog"', dlg_tag)
        self.assertNotIn("aria-modal", dlg_tag)
        self.assertIn("overscroll-behavior: contain", html_doc)
        self.assertIn("HTMLDialogElement.prototype", html_doc)
        self.assertIn("exhibit-zoom-btn", html_doc)
        # Non-MCQ self-grading controls
        self.assertIn('data-self-grade="correct"', html_doc)
        self.assertIn('data-self-grade="incorrect"', html_doc)

    def test_search_filters_hotkeys_unique_ids_offline_hygiene_and_hub_index(self) -> None:
        import re

        ai103 = json.loads((REPO_AZURE / "data" / "ai-103.json").read_text(encoding="utf-8"))[:12]
        html_doc = builder_mod.build_html("ai-103", ai103)

        # 100% offline: no Google Fonts or remote scripts/stylesheets, and no ResizeObserver header feedback loop
        self.assertNotIn("fonts.googleapis.com", html_doc)
        self.assertNotIn("min-block-size: var(--header-height)", html_doc)

        # Every id="..." in the generated HTML must be unique
        ids = re.findall(r'\bid="([^"]+)"', html_doc)
        dupes = {x for x in ids if ids.count(x) > 1}
        self.assertEqual(dupes, set(), f"Duplicate HTML IDs found: {dupes}")

        # Search landmark (<search>), filter chips, bookmark, skill-area map toggle, portable storage, and fixed 'a' hotkey
        self.assertIn('<search class="study-toolbar"', html_doc)
        self.assertIn('id="question-search"', html_doc)
        for flt in ("unreviewed", "incorrect", "bookmarked", "casestudy", "contested"):
            self.assertIn(f'data-filter="{flt}"', html_doc)
        self.assertIn("btn-bookmark", html_doc)
        self.assertIn('data-map-mode="skill"', html_doc)
        self.assertIn("examguide-v2-ai-103", html_doc)
        # Pressing 'a' must invoke toggleCurrentAnswer / updateAnswerFeedback
        self.assertRegex(html_doc, r"e\.key\.toLowerCase\(\)\s*===\s*'a'[\s\S]{0,180}(?:toggleQuestionReveal|updateAnswerFeedback)")

        # Cross-exam index hub
        hub_html = builder_mod.build_index_html(
            [
                {"exam": "ai-103", "count": 161, "topics": 5},
                {"exam": "ai-300", "count": 107, "topics": 5},
                {"exam": "ai-500", "count": 18, "topics": 4},
                {"exam": "dp-600", "count": 199, "topics": 3},
                {"exam": "dp-700", "count": 139, "topics": 3},
                {"exam": "dp-800", "count": 42, "topics": 3},
            ]
        )
        self.assertNotIn("fonts.googleapis.com", hub_html)
        self.assertIn("<article class=\"hub-card\"", hub_html)
        self.assertIn("2026 SQL &amp; Fabric AI", hub_html)
        self.assertIn("across all 6 certification guides", hub_html)
        for slug in ("ai-103", "ai-300", "ai-500", "dp-600", "dp-700", "dp-800"):
            self.assertIn(f"{slug}-examtopics-study-guide.html", hub_html)


class DP800SupportTests(unittest.TestCase):
    def test_dp_800_registered_across_crawler_sync_backfill_and_builder(self) -> None:
        self.assertIn("dp-800", crawler_mod.DEFAULT_EXAMS)
        self.assertIn("dp-800.json", sync_jsonl.DEFAULT_DATA_FILES)
        self.assertTrue(any(p.name == "dp-800.json" for p in backfill_mod.TARGETS))
        self.assertIn("dp-800", builder_mod.EXAM_TITLES)
        self.assertIn("dp-800", builder_mod.TOPIC_LABELS)
        self.assertIn("dp-800", builder_mod.SKILL_AREA_LABELS)
        html_doc = builder_mod.build_html("dp-800", [])
        self.assertIn('href="dp-800-examtopics-study-guide.html" aria-current="page"', html_doc)

    def test_dp_800_skill_area_classification_and_enrichment(self) -> None:
        import enrich_ai_exams  # type: ignore

        self.assertEqual(len(enrich_ai_exams.DP_800_SKILL_AREAS), 3)
        q_sql = {
            "exam": "dp-800",
            "topic": 4,
            "question_number": 1,
            "question_id": "800001",
            "question_text": "You need to write a T-SQL query using JSON_OBJECTAGG and REGEXP_LIKE.",
            "choices": [],
            "most_voted_answer": "JSON_OBJECTAGG &amp;gt; REGEXP_LIKE",
            "comments": [],
        }
        q_sec = {
            "exam": "dp-800",
            "topic": 4,
            "question_number": 2,
            "question_id": "800002",
            "question_text": "You need to configure Row-Level Security (RLS), Query Store, and Data API builder (DAB) in a SQL Database Project.",
            "choices": [],
            "most_voted_answer": None,
            "comments": [
                {
                    "comment_id": "91",
                    "text": "Box 1: CREATE SECURITY POLICY\nBox 2: Data API builder",
                    "upvotes": 3,
                    "badges": ["Highly Voted"],
                }
            ],
        }
        q_ai = {
            "exam": "dp-800",
            "topic": 4,
            "question_number": 3,
            "question_id": "800003",
            "question_text": "You need to implement RAG and hybrid vector search using VECTOR_DISTANCE, VECTOR_SEARCH, and sp_invoke_external_rest_endpoint.",
            "choices": [],
            "most_voted_answer": "VECTOR_SEARCH",
            "comments": [],
        }
        stats = enrich_ai_exams.enrich_exam_records("dp-800", [q_sql, q_sec, q_ai])
        self.assertEqual(q_sql["skill_area"], 1)
        self.assertEqual(q_sec["skill_area"], 2)
        self.assertEqual(q_ai["skill_area"], 3)
        self.assertEqual(q_sql["most_voted_answer"], "JSON_OBJECTAGG > REGEXP_LIKE")
        self.assertIn("CREATE SECURITY POLICY", q_sec["most_voted_answer"])
        self.assertGreaterEqual(stats.get("backfilled_non_mcq", 0), 1)

    def test_dp_800_case_study_headings_company_grouping_and_emdash_yes_no(self) -> None:
        import enrich_ai_exams  # type: ignore

        dp800 = json.loads((REPO_AZURE / "data" / "dp-800.json").read_text(encoding="utf-8"))
        q11 = next(q for q in dp800 if q["question_id"] == "404372")
        q116 = next(q for q in dp800 if q["question_id"] == "419635")
        self.assertEqual(enrich_ai_exams.detect_case_study_group(q11), ("dp-800-contoso", "Contoso"))
        self.assertEqual(enrich_ai_exams.detect_case_study_group(q116), ("dp-800-fabrikam", "Fabrikam"))

        _, pre, prompt = builder_mod.split_question_text(q11["question_text"])
        sections = builder_mod.parse_case_study_sections(pre, prompt=prompt)
        titles = [s["title"] for s in sections]
        self.assertIn("Database Performance and Requirements", titles)
        self.assertIn("AI Search, Embeddings, and Vector Indexing", titles)
        self.assertIn("Development Requirements", titles)
        rel_titles = [s["title"] for s in sections if s["relevant"]]
        self.assertIn("Development Requirements", rel_titles)

        self.assertEqual(
            backfill_mod._format_answer("Yes — No — Yes\nSemantic attributes belong in the embedding text."),
            "Yes, No, Yes",
        )
        self.assertIsNotNone(enrich_ai_exams.META_CHATTER_RE.search("The answer of examtopics is correct"))


class UnifiedPortfolioAndStateTests(unittest.TestCase):
    def test_merge_state_files_and_per_exam_discovery_retirement(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            s1 = tdir / "s1.json"
            s2 = tdir / "s2.json"
            merged = tdir / "merged.json"
            s1.write_text(
                json.dumps(
                    {
                        "list_pages_completed": [1, 2],
                        "urls_collected": {
                            "ai-103": [{"id": "10", "exam": "ai-103", "topic": 1, "qnum": 1, "path": "/p10/", "title": "T10"}]
                        },
                        "urls_processed": ["/p10/"],
                        "errors": {},
                    }
                ),
                encoding="utf-8",
            )
            s2.write_text(
                json.dumps(
                    {
                        "list_pages_completed": [1],
                        "urls_collected": {
                            "dp-800": [{"id": "20", "exam": "dp-800", "topic": 1, "qnum": 1, "path": "/p20/", "title": "T20"}]
                        },
                        "urls_processed": ["/p20/"],
                        "errors": {},
                    }
                ),
                encoding="utf-8",
            )
            out_state = crawler_mod.merge_state_files([s1, s2], merged)
            self.assertEqual(set(out_state["urls_processed"]), {"/p10/", "/p20/"})
            self.assertEqual(out_state["list_pages_completed_by_exam"]["ai-103"], [1, 2])
            self.assertEqual(out_state["list_pages_completed_by_exam"]["dp-800"], [1])

            # Adding a new exam ("dp-750") alongside "ai-103" MUST still scan page 1
            # and per-exam empty streak retires dp-750 at page 2 while dp-900 continues!
            c = crawler_mod.Crawler(
                output_dir=tdir,
                exams={"ai-103", "dp-750", "dp-900"},
                state_path=merged,
                stop_after_empty_pages=2,
            )

            visited_pages: list[int] = []

            async def fake_list_page(page: int):
                visited_pages.append(page)
                res = {"ai-103": [], "dp-750": [], "dp-900": []}
                if page == 2:
                    res["dp-900"].append(
                        {"id": "9001", "exam": "dp-900", "topic": 1, "qnum": 1, "path": "/dp900-1/", "title": "DP900"}
                    )
                return res, 10

            c._crawl_list_page = fake_list_page  # type: ignore[method-assign]
            asyncio.run(c.discover_urls())
            # Page 1 was NOT skipped despite ai-103 having [1, 2], because dp-750 & dp-900 needed page 1!
            self.assertIn(1, visited_pages)
            # dp-750 retired after pages 1, 2 (2 empty); dp-900 hit on page 2 and retired after pages 3, 4 (2 empty) -> stopped at page 4
            self.assertEqual(visited_pages, [1, 2, 3, 4])

    def test_four_tier_hub_section_ordering_and_heading_hierarchy(self) -> None:
        import re

        all_slugs = [
            "ai-500", "ab-100", "az-401",
            "ai-103", "ai-200", "ai-300", "dp-600", "dp-700", "dp-750", "dp-800", "pl-300",
            "ab-620", "ab-410", "ab-400", "ab-210", "ab-250", "ab-650", "ab-730", "ab-731", "sc-500",
            "gh-300", "gh-600", "gh-200", "gh-500", "gh-100", "gh-900",
            "az-900", "ai-901", "dp-900", "ab-900",
        ]
        for slug in all_slugs:
            self.assertIn(slug, builder_mod.EXAM_TITLES, f"Missing title for {slug}")
            self.assertIn(slug, builder_mod.TOPIC_LABELS, f"Missing topics for {slug}")
            self.assertIn(slug, builder_mod.SKILL_AREA_LABELS, f"Missing skills for {slug}")
            self.assertIn(slug, crawler_mod.DEFAULT_EXAMS, f"Missing default exam {slug}")

        hub_html = builder_mod.build_index_html(
            [{"exam": s, "count": 0 if s == "az-401" else 25, "topics": 3} for s in all_slugs]
        )
        # 4 tier sections in strict vertical order: Expert -> Associate -> GitHub -> Beginner
        idx_expert = hub_html.index('id="tier-expert"')
        idx_assoc = hub_html.index('id="tier-associate"')
        idx_github = hub_html.index('id="tier-github"')
        idx_beginner = hub_html.index('id="tier-beginner"')
        self.assertLess(idx_expert, idx_assoc)
        self.assertLess(idx_assoc, idx_github)
        self.assertLess(idx_github, idx_beginner)

        # AI-500 in Expert (above Associate), GH-300 in GitHub (below Associate), DP-900 & AI-901 in Beginner (below all others)
        self.assertLess(hub_html.index('data-exam-card="ai-500"'), idx_assoc)
        self.assertGreater(hub_html.index('data-exam-card="dp-750"'), idx_assoc)
        self.assertLess(hub_html.index('data-exam-card="dp-750"'), idx_github)
        self.assertGreater(hub_html.index('data-exam-card="pl-300"'), idx_assoc)
        self.assertLess(hub_html.index('data-exam-card="pl-300"'), idx_github)
        self.assertGreater(hub_html.index('data-exam-card="gh-300"'), idx_github)
        self.assertLess(hub_html.index('data-exam-card="gh-300"'), idx_beginner)
        self.assertGreater(hub_html.index('data-exam-card="az-900"'), idx_beginner)
        self.assertGreater(hub_html.index('data-exam-card="ai-901"'), idx_beginner)
        self.assertGreater(hub_html.index('data-exam-card="dp-900"'), idx_beginner)

        # Sequential heading hierarchy: <h1> -> <h2> (tiers) -> <h3> (cards), plus <search> and text-wrap: balance
        headings = [int(m) for m in re.findall(r"<h([1-6])\b", hub_html)]
        self.assertEqual(headings[0], 1)
        for prev_h, next_h in zip(headings, headings[1:]):
            self.assertLessEqual(next_h - prev_h, 1, f"Skipped heading level {prev_h} -> {next_h}")
        self.assertIn("<search", hub_html)
        self.assertIn("text-wrap: balance", hub_html)

    def test_hub_and_guides_render_non_nested_official_registration_links(self) -> None:
        from html.parser import HTMLParser

        all_slugs = [item["slug"] for item in builder_mod.EXAM_CATALOG]
        self.assertEqual(len(all_slugs), 30)
        for slug in all_slugs:
            reg_url = builder_mod.EXAM_REGISTRATION_URLS.get(slug, "")
            self.assertTrue(
                reg_url.startswith("https://learn.microsoft.com/en-us/credentials/certifications/"),
                f"Missing or invalid registration URL for {slug}: {reg_url}",
            )
            self.assertTrue(
                reg_url.endswith("/?practice-assessment-type=certification"),
                f"Expected ?practice-assessment-type=certification on {slug}: {reg_url}",
            )

        self.assertEqual(
            builder_mod.EXAM_REGISTRATION_URLS["ai-103"],
            "https://learn.microsoft.com/en-us/credentials/certifications/azure-ai-apps-and-agents-developer-associate/?practice-assessment-type=certification",
        )
        self.assertEqual(
            builder_mod.EXAM_REGISTRATION_URLS["pl-300"],
            "https://learn.microsoft.com/en-us/credentials/certifications/data-analyst-associate/?practice-assessment-type=certification",
        )
        self.assertEqual(
            builder_mod.EXAM_REGISTRATION_URLS["az-900"],
            "https://learn.microsoft.com/en-us/credentials/certifications/azure-fundamentals/?practice-assessment-type=certification",
        )

        hub_html = builder_mod.build_index_html(
            [{"exam": s, "count": 10, "topics": 3} for s in all_slugs]
        )

        # Verify zero nested <a> elements and zero <a ...><article> wrappers
        class AnchorNestingAudit(HTMLParser):
            def __init__(self) -> None:
                super().__init__()
                self.anchor_depth = 0
                self.nested_anchors = 0
                self.articles_inside_anchor = 0

            def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
                if tag == "a":
                    if self.anchor_depth > 0:
                        self.nested_anchors += 1
                    self.anchor_depth += 1
                elif tag == "article" and self.anchor_depth > 0:
                    self.articles_inside_anchor += 1

            def handle_endtag(self, tag: str) -> None:
                if tag == "a" and self.anchor_depth > 0:
                    self.anchor_depth -= 1

        audit = AnchorNestingAudit()
        audit.feed(hub_html)
        self.assertEqual(audit.nested_anchors, 0)
        self.assertEqual(audit.articles_inside_anchor, 0)

        # Every card must have a stretched primary heading link and an independent footer registration link
        for slug in all_slugs:
            code = slug.upper()
            reg_url = builder_mod.EXAM_REGISTRATION_URLS[slug]
            self.assertIn(reg_url, hub_html)
            self.assertIn(f"Register for {code} on Microsoft Learn", hub_html)

        self.assertIn("a.hub-card-link::after", hub_html)
        self.assertIn("a:not(.hub-card-link)", hub_html)

        # Individual HTML and Markdown study guides must also surface the official registration link
        guide_html = builder_mod.build_html("ai-103", [])
        guide_md = builder_mod.build_markdown("ai-103", [])
        self.assertIn(builder_mod.EXAM_REGISTRATION_URLS["ai-103"], guide_html)
        self.assertIn(builder_mod.EXAM_REGISTRATION_URLS["ai-103"], guide_md)


class PL300AZ900AndPublicViewTests(unittest.TestCase):
    def test_pl_300_and_az_900_registered_across_pipeline(self) -> None:
        for slug in ("pl-300", "az-900"):
            self.assertIn(slug, crawler_mod.DEFAULT_EXAMS)
            self.assertIn(f"{slug}.json", sync_jsonl.DEFAULT_DATA_FILES)
            self.assertTrue(any(p.name == f"{slug}.json" for p in backfill_mod.TARGETS))
            self.assertIn(slug, builder_mod.EXAM_META_BY_SLUG)
            self.assertIn(slug, builder_mod.EXAM_TITLES)
            self.assertIn(slug, builder_mod.EXAM_REGISTRATION_URLS)
            self.assertIn(slug, builder_mod.SKILL_AREA_LABELS)
            self.assertIn(slug, builder_mod.TOPIC_LABELS)
        self.assertEqual(len(builder_mod.SKILL_AREA_LABELS["pl-300"]), 4)
        self.assertEqual(len(builder_mod.SKILL_AREA_LABELS["az-900"]), 3)

    def test_pl_300_and_az_900_classifiers_and_case_study_companies(self) -> None:
        import enrich_ai_exams  # type: ignore

        pl_samples = [
            (1, "In Power Query Editor, you connect using DirectQuery storage mode and profile column quality."),
            (2, "Create a DAX measure using CALCULATE and SAMEPERIODLASTYEAR in a star schema semantic model."),
            (3, "Configure a report tooltip page, bookmark button, drillthrough filter, and Q&A visual."),
            (4, "Assign workspace Viewer role, configure Row-Level Security (RLS), and apply sensitivity labels."),
        ]
        for expected_area, stem in pl_samples:
            q = {"exam": "pl-300", "topic": 6, "question_number": expected_area, "question_text": stem, "choices": []}
            area_id, _ = enrich_ai_exams.classify_pl_300_skill_area(q)
            self.assertEqual(area_id, expected_area, f"PL-300 mismatch for: {stem}")

        az_samples = [
            (1, "Explain the difference between CapEx and OpEx, IaaS vs PaaS vs SaaS, and the shared responsibility model."),
            (2, "Deploy Azure Virtual Machines across Availability Zones inside a VNet connected via ExpressRoute and Entra ID MFA."),
            (3, "Use Azure Pricing Calculator, Azure Policy, Resource Locks, Cost Management tags, and Azure Monitor Log Analytics."),
        ]
        for expected_area, stem in az_samples:
            q = {"exam": "az-900", "topic": 1, "question_number": expected_area, "question_text": stem, "choices": []}
            area_id, _ = enrich_ai_exams.classify_az_900_skill_area(q)
            self.assertEqual(area_id, expected_area, f"AZ-900 mismatch for: {stem}")

        q_tw = {
            "exam": "pl-300",
            "topic": 1,
            "question_number": 1,
            "question_text": (
                "Case Study\nOverview\nTailwind Traders is a retail company with regional stores.\n"
                "Existing Environment\nData is stored in SQL Server.\n"
                "Requirements\nBuild a Power BI dashboard.\n"
                "Which storage mode should you use?"
            ),
        }
        q_pw = {
            "exam": "pl-300",
            "topic": 1,
            "question_number": 2,
            "question_text": (
                "Case Study\nOverview\nProseware, Inc. sells manufacturing equipment.\n"
                "Existing Environment\nReports are hosted in Power BI Service.\n"
                "Requirements\nSecure datasets.\n"
                "Which workspace role should you assign?"
            ),
        }
        self.assertEqual(enrich_ai_exams.detect_case_study_group(q_tw)[0], "pl-300-tailwind-traders")
        self.assertEqual(enrich_ai_exams.detect_case_study_group(q_pw)[0], "pl-300-proseware-inc")

    def test_parse_2026_exam_view_cards_mcq_and_hotspot_answer_exhibits(self) -> None:
        view_html = """
        <html><body>
        <div class="card exam-question-card" id="qqq2">
          <div class="card-header">
            <strong>Question #2</strong> (Topic: Topic 1, Architect multi-agent solutions)
            <span class="question-title-topic pull-right">Topic 1</span>
          </div>
          <div class="card-body question-body" data-id="1018509">
            <p class="card-text">HOTSPOT<br/>Configure the multi-agent orchestration.<br/><img src="https://img.examtopics.com/ai-500/image1.png"/></p>
            <div class="card-text question-answer bg-light" id="ccc1018509">
              <span><strong>Correct Answer:</strong> <img src="https://img.examtopics.com/ai-500/image2.png"/></span>
            </div>
          </div>
        </div>
        <div class="card exam-question-card" id="qqq6">
          <div class="card-header">
            <strong>Question #6</strong> (Topic: Topic 1, Architect multi-agent solutions)
            <span class="question-title-topic pull-right">Topic 1</span>
          </div>
          <div class="card-body question-body" data-id="1018513">
            <p class="card-text">Which orchestration design should you use?</p>
            <div class="question-choices-container">
              <ul class="choice-listAr">
                <li class="multi-choice-item"><span class="multi-choice-letter" data-choice-letter="A">A.</span> Option A</li>
                <li class="multi-choice-item"><span class="multi-choice-letter" data-choice-letter="B">B.</span> Option B</li>
                <li class="multi-choice-item"><span class="multi-choice-letter" data-choice-letter="C">C.</span> Option C</li>
                <li class="multi-choice-item"><span class="multi-choice-letter" data-choice-letter="D">D.</span> Option D</li>
              </ul>
            </div>
            <div class="card-text question-answer bg-light" id="ccc1018513">
              <div class="flex justify-between">
                <span><strong>Correct Answer:</strong><strong class="ml-1">D</strong></span>
                <p class="text-sm">Community vote currently supports <span>Answer B</span></p>
              </div>
            </div>
          </div>
        </div>
        </body></html>
        """
        with tempfile.TemporaryDirectory() as tmp:
            c = crawler_mod.Crawler(output_dir=Path(tmp), exams={"ai-500"})
            cards = c._parse_exam_view_html(view_html, "ai-500", "https://www.examtopics.com/exams/microsoft/ai-500/view/")
            self.assertEqual(len(cards), 2)

            # Card Q2: non-MCQ hotspot with separated stem exhibit & answer exhibit
            q2 = cards[0]
            self.assertEqual(q2["topic"], 1)
            self.assertEqual(q2["question_number"], 2)
            self.assertEqual(q2["question_type"], "hotspot")
            self.assertIn("image1.png", q2["raw_html"])
            self.assertEqual(q2["answer_image_urls"], ["https://img.examtopics.com/ai-500/image2.png"])
            self.assertEqual(q2["correct_answers"], [])

            # Card Q6: MCQ with 2026 .question-answer Correct Answer: D + community vote B
            q6 = cards[1]
            self.assertEqual(q6["topic"], 1)
            self.assertEqual(q6["question_number"], 6)
            self.assertEqual(q6["correct_answers"], ["D"])
            self.assertEqual(q6["most_voted_answer"], "B")
            self.assertTrue(q6["choices"][3]["correct"])
            self.assertFalse(q6["choices"][0]["correct"])

    def test_harvest_public_view_cards_skips_existing_discussion_slots(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            c = crawler_mod.Crawler(output_dir=out, exams={"ai-500"})
            existing = {
                "discussion_id": "430657",
                "exam": "ai-500",
                "topic": 1,
                "question_number": 1,
                "question_id": "430657",
                "question_text": "Existing discussion Q1",
                "choices": [],
                "correct_answers": [],
                "most_voted_answer": "B",
                "comments": [{"comment_id": "1", "text": "Disc", "upvotes": 2}],
            }
            (out / "ai-500.json").write_text(json.dumps([existing]), encoding="utf-8")
            fake_cards = [
                {
                    "discussion_id": "view-1-1",
                    "exam": "ai-500",
                    "topic": 1,
                    "question_number": 1,
                    "question_id": "1018508",
                    "question_text": "View Q1 duplicate",
                    "raw_html": "View Q1 duplicate",
                    "choices": [],
                    "correct_answers": ["C"],
                    "most_voted_answer": "C",
                    "comments": [],
                },
                {
                    "discussion_id": "view-1-2",
                    "exam": "ai-500",
                    "topic": 1,
                    "question_number": 2,
                    "question_id": "1018509",
                    "question_text": "HOTSPOT Q2",
                    "raw_html": "HOTSPOT Q2",
                    "choices": [],
                    "correct_answers": [],
                    "most_voted_answer": "Official ExamTopics answer key (see exhibit below)",
                    "answer_exhibits": [{"kind": "image", "src": "assets/exhibits/ai-500/1018509_ans_0.png", "local_path": "assets/exhibits/ai-500/1018509_ans_0.png", "alt": "Official answer key exhibit"}],
                    "_backfill_source": {"confidence": "official_view_key", "upvotes": 0, "pattern": "exam_view_page_1"},
                    "comments": [],
                },
            ]
            c._fetch_exam_view_cards = AsyncMock(return_value=fake_cards)  # type: ignore[method-assign]
            results: dict[str, list[dict[str, object]]] = {"ai-500": []}
            asyncio.run(c.harvest_public_view_cards(results))
            self.assertEqual(len(results["ai-500"]), 1)
            self.assertEqual(results["ai-500"][0]["question_number"], 2)

    def test_backfill_preserves_answer_exhibits_and_builder_hides_spoilers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp) / "ai-500.json"
            ex_file = Path(tmp) / "assets" / "exhibits" / "ai-500" / "1018509_ans_0.png"
            ex_file.parent.mkdir(parents=True, exist_ok=True)
            ex_file.write_bytes(b"pngbytes")
            rec = {
                "discussion_id": "view-1-2",
                "exam": "ai-500",
                "topic": 1,
                "question_number": 2,
                "question_id": "1018509",
                "question_text": "HOTSPOT\nConfigure agents.",
                "question_type": "hotspot",
                "exhibits": [],
                "answer_exhibits": [
                    {
                        "kind": "image",
                        "src": "assets/exhibits/ai-500/1018509_ans_0.png",
                        "local_path": str(ex_file),
                        "alt": "Official answer key exhibit",
                    }
                ],
                "choices": [],
                "correct_answers": [],
                "most_voted_answer": "Official ExamTopics answer key (see exhibit below)",
                "_backfill_source": {"confidence": "official_view_key", "upvotes": 0, "pattern": "exam_view_page_1"},
                "comments": [],
            }
            tpath.write_text(json.dumps([rec]), encoding="utf-8")

            backfill_mod.process_file(tpath, apply=True, loose=True, reprocess=True)
            saved = json.loads(tpath.read_text(encoding="utf-8"))[0]
            self.assertEqual(saved["most_voted_answer"], "Official ExamTopics answer key (see exhibit below)")

            rendered_html = builder_mod.render_question_html(saved)
            idx_shell = rendered_html.index('class="answer-shell"')
            idx_revealed = rendered_html.index('class="answer-revealed"')
            idx_ans_img = rendered_html.index("1018509_ans_0.png")
            self.assertGreater(idx_ans_img, idx_shell)
            self.assertGreater(idx_ans_img, idx_revealed)
            self.assertIn("Official answer key", rendered_html)
            self.assertIn("Official ExamTopics key", rendered_html)
            self.assertIn("exhibit-zoom-btn", rendered_html)

            rendered_md = builder_mod.build_markdown("ai-500", [saved])
            self.assertIn("**Answer exhibits**", rendered_md)
            self.assertLess(rendered_md.index("**Most voted:**"), rendered_md.index("**Answer exhibits**"))


class BackfillMissingAnswersTests(unittest.TestCase):
    def test_crawler_unescapes_double_encoded_comment_entities(self) -> None:
        html_doc = """
        <html><body>
        <div class="question-body" data-id="412433">
          <p class="card-text">HOTSPOT<br/>Configure deployment.</p>
        </div>
        <div class="comment-container" data-comment-id="1">
          <h5 class="comment-username">profitchannel</h5>
          <div class="comment-content">&amp;quot;the data must remain in the EU&amp;quot; &amp;gt; Standard</div>
          <span class="upvote-count">11 times</span>
        </div>
        </body></html>
        """
        with tempfile.TemporaryDirectory() as tmp:
            c = crawler_mod.Crawler(output_dir=Path(tmp), exams={"ai-103"})
            meta = {"id": "412433", "exam": "ai-103", "topic": 1, "qnum": 1, "path": "/q1/"}
            q = c._parse_discussion_html(html_doc, "https://www.examtopics.com/q1/", meta)
            self.assertEqual(q.comments[0].text, '"the data must remain in the EU" > Standard')

    def test_backfill_rejects_wrong_thread_mcq_questions_and_bare_confirmations(self) -> None:
        comments = [
            {
                "comment_id": "10",
                "text": "So what is the difference between the 2 choices of the first option?",
                "upvotes": 4,
                "badges": [],
            },
            {
                "comment_id": "11",
                "text": "Answer is correct; ref: https://learn.microsoft.com/en-us/azure/",
                "upvotes": 5,
                "badges": [],
            },
            {
                "comment_id": "12",
                "text": (
                    "Correct Answer: A — Add a reflection pass before the responses are returned.\n"
                    "• Response streaming (B) only changes delivery.\n"
                    "• Increasing presence_penalty (C) discourages repetition."
                ),
                "upvotes": 1,
                "badges": [],
            },
            {
                "comment_id": "13",
                "text": (
                    "Provide access to AI1 by using: An API key\n"
                    "Connect to the deployment by using: A deployment name"
                ),
                "upvotes": 8,
                "badges": ["Highly Voted"],
            },
        ]
        cand, score, _ = backfill_mod._pick_candidate(comments, loose=True)
        self.assertIsNotNone(cand)
        self.assertEqual(cand["comment_id"], "13")  # type: ignore[index]
        self.assertGreater(score or 0, 150)

    def test_format_answer_extracts_concise_lines_without_pipe_flattening(self) -> None:
        raw = (
            "Correct Answers\n"
            "HTTP Method: PUT\n"
            "kind: &quot;CognitiveServices&quot;\n"
            "Explanations\n"
            "HTTP Method (PUT): In Azure Resource Manager REST APIs, creation uses PUT.\n"
            "P.S.\n"
            "Extra commentary that should not appear in the summary card."
        )
        formatted = backfill_mod._format_answer(raw)
        self.assertEqual(formatted, 'HTTP Method: PUT\nkind: "CognitiveServices"')
        self.assertNotIn(" | ", formatted)
        self.assertNotIn("&quot;", formatted)
        self.assertNotIn("Extra commentary", formatted)

    def test_empty_exam_guide_hides_filter_empty_and_floating_pager(self) -> None:
        html_out = builder_mod.build_html("az-401", [])
        self.assertIn("No public ExamTopics discussion threads are published yet for AZ-401.", html_out)
        self.assertIn("emptyEl.hidden = ids.length === 0 || visibleIds.length > 0;", html_out)
        self.assertIn("if (navFloating) navFloating.hidden = ids.length === 0;", html_out)


if __name__ == "__main__":
    unittest.main()
