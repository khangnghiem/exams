#!/usr/bin/env python3
"""Enrich AI-103, AI-300, and AI-500 datasets with official Microsoft Learn
skill areas, case-study group identifiers, HTML-entity cleanup, and curated
community notes for remaining non-MCQ threads.

Historical DP-600 and DP-700 datasets are intentionally never modified by this
script (see F-01 / F-02 BR-01).

Usage (from azure/ or repo root):
    python3 azure/scripts/enrich_ai_exams.py           # dry-run summary
    python3 azure/scripts/enrich_ai_exams.py --apply   # write updates to data/ai-*.json
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_AZURE = SCRIPTS_DIR.parent
DATA_DIR = REPO_AZURE / "data"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build_study_guide as bsg  # noqa: E402
import backfill_missing_answers as bma  # noqa: E402

AI_103_SKILL_AREAS: dict[int, str] = {
    1: "Plan and manage an Azure AI solution",
    2: "Implement generative AI and agentic solutions",
    3: "Implement computer vision solutions",
    4: "Implement text analysis solutions",
    5: "Implement information extraction solutions",
}

AI_300_SKILL_AREAS: dict[int, str] = {
    2: "Design and implement an MLOps infrastructure",
    3: "Implement machine learning model lifecycle and operations",
    4: "Design and implement a GenAIOps infrastructure",
    5: "Implement generative AI quality assurance and observability",
    6: "Optimize generative AI systems and model performance",
}

AI_500_SKILL_AREAS: dict[int, str] = {
    1: "Architect multi-agent solutions",
    2: "Develop multi-agent solutions in Azure",
    3: "Evaluate, optimize, and monitor multi-agent solutions",
    4: "Secure, govern, and deploy multi-agent solutions",
}

DP_800_SKILL_AREAS: dict[int, str] = {
    1: "Design and develop database solutions",
    2: "Secure, optimize, and deploy database solutions",
    3: "Implement AI capabilities in database solutions",
}

PL_300_SKILL_AREAS: dict[int, str] = {
    1: "Prepare the data",
    2: "Model the data",
    3: "Visualize and analyze the data",
    4: "Manage and secure Power BI",
}

AZ_900_SKILL_AREAS: dict[int, str] = {
    1: "Describe cloud concepts",
    2: "Describe Azure architecture and services",
    3: "Describe Azure management and governance",
}

# Verified MCQ consensus overrides for legacy 2022-2023 threads lacking voter badges.
CURATED_MCQ_ANSWERS: dict[str, list[str]] = {
    # DP-900 Q1.144 ("option C" + 24-upvote "It has to be OLAP")
    "36231": ["C"],
    # DP-900 Q1.280 ("SELECT, INSERT, and UPDATE" -> C: Data Manipulation Language (DML))
    "127008": ["C"],
    # AZ-900 legacy 2022-2024 threads lacking voter badges
    "61336": ["A"],   # Q1.278: Conditional Access policy
    "45710": ["B"],   # Q1.313: Premier support plan retired -> No
    "9057": ["A"],    # Q1.318: Professional Direct includes phone & email -> Yes
    "17297": ["B"],   # Q1.370: Removing unused Entra groups does not reduce cost -> No
    "85491": ["A"],   # Q1.376: LRS maintains 3 copies
    "84576": ["B"],   # Q1.384: RBAC roles grant permission to AVD resources
}

META_CHATTER_RE = re.compile(
    r"(?:\bfound\s+in\s+exam\b|\bin\s+exam\s+today\b|\bhow\s+many\s+questions\b|"
    r"\bpassed\s+the\s+exam\b|\banyone\s+know\b|\bplease\s+share\b|"
    r"\banswer\s+of\s+examtopics\s+is\s+(?:correct|right|wrong)\b)",
    re.IGNORECASE,
)

STOPWORDS = {
    "the", "and", "for", "that", "with", "this", "from", "your", "you", "need",
    "must", "use", "using", "should", "which", "what", "how", "each", "select",
    "answer", "correct", "solution", "following", "requirements", "configured",
    "configure", "project", "project1", "agent", "agent1", "azure", "microsoft",
    "foundry", "model", "models", "data", "into", "when", "have", "will", "are",
}


def classify_ai_103_skill_area(q: dict[str, Any]) -> tuple[int, str]:
    """Deterministically map an AI-103 question to one of Microsoft's 5
    official AI-103 skill areas, weighting the specific prompt & choices
    heavily so case-study wrappers do not drown out question intent.
    """
    _, preamble, prompt = bsg.split_question_text(q.get("question_text", ""))
    choices_txt = " ".join(
        (c.get("text") or "") + " " + re.sub(r"<[^>]+>", " ", c.get("text_html") or "")
        for c in (q.get("choices") or [])
    )
    mv_txt = str(q.get("most_voted_answer") or "")
    comments_txt = " ".join((c.get("text") or "") for c in (q.get("comments") or [])[:2])
    primary = f"{prompt} {choices_txt} {mv_txt}".lower()
    secondary = f"{comments_txt}".lower()
    if not preamble:
        primary = f"{q.get('question_text', '')} {choices_txt} {mv_txt}".lower()

    scores: dict[int, float] = {1: 0.0, 2: 0.0, 3: 0.0, 4: 0.0, 5: 0.0}

    def _add(area: int, patterns: list[tuple[str, float]]) -> None:
        for pat, weight in patterns:
            if re.search(pat, primary, flags=re.IGNORECASE):
                scores[area] += weight
            elif re.search(pat, secondary, flags=re.IGNORECASE):
                scores[area] += weight * 0.35

    # Area 5: Implement information extraction solutions
    _add(
        5,
        [
            (r"content\s+understanding", 7.0),
            (r"document\s+intelligence", 7.0),
            (r"\bfield\s+(?:value\s+type|method|schema)\b", 6.0),
            (r"\b(?:invoice|invoices|receipt|receipts|procurement\s+documents|contract\s+terms|tax\s+form|w-2|id\s+document)\b", 5.0),
            (r"\b(?:prebuilt-invoice|prebuilt-layout|prebuilt-receipt|document\s+analyzer|custom\s+analyzer)\b", 6.5),
            (r"\bextract\s+structured\b|\binformation\s+extraction\b|\bform\s+recognizer\b", 5.5),
        ],
    )

    # Area 3: Implement computer vision solutions
    _add(
        3,
        [
            (r"azure\s+vision|ai\s+vision|computer\s+vision|custom\s+vision", 7.0),
            (r"\bvideo\s+generation\b|\bgenerate\s+videos?\b|client\.videos\.|\bsora\b", 7.0),
            (r"\bimage\s+generation\b|\bdall-e\b|\bgpt-image\b", 6.5),
            (r"\b(?:object\s+detection|image\s+classification|face\s+api|face\s+detection|liveness|spatial\s+analysis|optical\s+character\s+recognition|\bocr\b|read\s+api)\b", 6.0),
            (r"\bimage\s+analysis\b|\banalyze\s+images?\b|\bbounding\s+box\b", 5.5),
        ],
    )

    # Area 4: Implement text analysis solutions
    _add(
        4,
        [
            (r"analyzetext|analyze_text|textanalyticsclient|azure\s+ai\s+language|language\s+service|\bin\s+language\s+studio\b", 7.0),
            (r"\b(?:sentiment\s+analysis|opinion\s+mining|key\s+phrase|named\s+entity\s+recognition|\bner\b|entity\s+linking|language\s+detection)\b", 6.5),
            (r"\b(?:custom\s+text\s+classification|custom\s+question\s+answering|conversational\s+language\s+understanding|\bclu\b)\b", 7.0),
            (r"\b(?:translator|text\s+translation|document\s+translation|speech\s+to\s+text|text\s+to\s+speech|speech\s+service|ssml)\b", 6.5),
            (r"personally\s+identifiable\s+information\s*\(pii\)\s*detection\s+in\s+text|redact\s+pii", 4.5),
        ],
    )

    # Area 1: Plan and manage an Azure AI solution (infra, auth/RBAC, deployments/PTU, CI/CD, Responsible AI/guardrails, containers)
    _add(
        1,
        [
            (r"\b(?:prompt\s+shields?|spotlighting|content\s+filter|content\s+safety|harmful\s+content|jailbreak|indirect\s+attack|image\s+moderation|self-harm|violence\s+content)\b", 5.5),
            (r"\b(?:rbac|role-based\s+access|managed\s+identity|defaultazurecredential|entra\s+id|least\s+privilege|key-based\s+access|api\s+keys?\s+must\s+not|private\s+endpoint|virtual\s+network|customer-managed\s+key|cmk)\b", 5.0),
            (r"\b(?:provisioned\s+throughput|\bptu\b|global\s+standard|data\s+zone|standard\s+deployment|quota|rate\s+limit|tokens\s+per\s+minute|\btpm\b|cost\s+footprint|billing\s+org|disconnected\s+container|docker\s+run)\b", 5.5),
            (r"\b(?:github\s+actions|azure\s+devops|ci/cd|oidc|federated\s+credential|bicep|arm\s+template)\b", 4.5),
            (r"\bcentrally\s+manage\b.*\bcredentials\b|\bproject\s+connection\b", 4.5),
        ],
    )

    # Area 2: Implement generative AI and agentic solutions (agents, workflows, tools, memory, RAG, tracing, evals, prompt tuning)
    _add(
        2,
        [
            (r"\b(?:agent\s+service|multi-agent|orchestrat|subagent|workflow|power\s+fx|ask_question|human\s+approval|human-in-the-loop)\b", 5.0),
            (r"\b(?:tool_choice|tool\s+_choice|function\s+calling|openapi\s+tool|mcp\b|model\s+context\s+protocol|code\s+interpreter|bing\s+search|file\s+search)\b", 5.5),
            (r"\b(?:conversation\s+history|agent\s+memory|memory_tool|thread|threads|session\s+state)\b", 5.0),
            (r"\b(?:retrieval-augmented|\brag\b|vector\s+search|semantic\s+ranker|hybrid\s+search|groundedness|reflection\s+pass|temperature|top_p)\b", 4.8),
            (r"\b(?:opentelemetry|application\s+insights|traces\s+tab|latency\s+breakdown|span\s+attributes|hierarchical\s+spans|observability)\b", 4.8),
        ],
    )

    best_area = max(scores, key=lambda k: (scores[k], k == 2))
    if scores[best_area] == 0.0:
        best_area = 2
    return best_area, AI_103_SKILL_AREAS[best_area]


def classify_dp_800_skill_area(q: dict[str, Any]) -> tuple[int, str]:
    """Deterministically map a DP-800 question to one of Microsoft's 3 official
    DP-800 skill areas when ExamTopics places it in a flat or case-study topic.
    """
    _, preamble, prompt = bsg.split_question_text(q.get("question_text", ""))
    choices_txt = " ".join(
        (c.get("text") or "") + " " + re.sub(r"<[^>]+>", " ", c.get("text_html") or "")
        for c in (q.get("choices") or [])
    )
    mv_txt = str(q.get("most_voted_answer") or "")
    comments_txt = " ".join((c.get("text") or "") for c in (q.get("comments") or [])[:2])
    primary = f"{prompt} {choices_txt} {mv_txt}".lower()
    secondary = comments_txt.lower()
    if not preamble:
        primary = f"{q.get('question_text', '')} {choices_txt} {mv_txt}".lower()

    scores: dict[int, float] = {1: 0.0, 2: 0.0, 3: 0.0}

    def _add(area: int, patterns: list[tuple[str, float]]) -> None:
        for pat, weight in patterns:
            if re.search(pat, primary, flags=re.IGNORECASE):
                scores[area] += weight
            elif re.search(pat, secondary, flags=re.IGNORECASE):
                scores[area] += weight * 0.35

    # Area 3: Implement AI capabilities in database solutions
    _add(
        3,
        [
            (r"\b(?:vector_distance|vector_search|vector_normalize|vectorproperty|ai_generate_embeddings|ai_generate_chunks)\b", 8.0),
            (r"\b(?:external\s+model|create\s+external\s+model|alter\s+external\s+model|sp_invoke_external_rest_endpoint)\b", 7.5),
            (r"\b(?:embedding|embeddings|vector\s+index|vector\s+data\s+type|\bvector\s*\(\s*\d+\s*\)|diskann|\bann\b|\benn\b)\b", 6.5),
            (r"\b(?:hybrid\s+search|reciprocal\s+rank\s+fusion|\brrf\b|full-text\s+search|semantic\s+search|retrieval-augmented|\brag\b|chunking)\b", 6.0),
        ],
    )

    # Area 2: Secure, optimize, and deploy database solutions
    _add(
        2,
        [
            (r"\b(?:always\s+encrypted|dynamic\s+data\s+masking|masked\s+with|row-level\s+security|\brls\b|security\s+policy|ledger\s+digest|auditing)\b", 7.0),
            (r"\b(?:managed\s+identity|passwordless|database\s+scoped\s+credential|grant\s+|deny\s+|revoke\s+|least\s+privilege)\b", 5.5),
            (r"\b(?:query\s+store|execution\s+plan|deadlock|blocking|isolation\s+level|read\s+committed|snapshot\s+isolation|\bdmv\b|sys\.dm_)\b", 6.5),
            (r"\b(?:sql\s+database\s+project|dacpac|sqlproj|sqlpackage|schema\s+drift|ci/cd|github\s+actions)\b", 6.5),
            (r"\b(?:data\s+api\s+builder|\bdab\b|dab-config|graphql|change\s+event\s+streaming|\bces\b|change\s+data\s+capture|\bcdc\b|change\s+tracking|sql\s+trigger\s+binding|application\s+insights|log\s+analytics)\b", 6.5),
        ],
    )

    # Area 1: Design and develop database solutions
    _add(
        1,
        [
            (r"\b(?:json_object|json_array|json_arrayagg|json_objectagg|json_contains|openjson|json_value|json_query|json_path_exists|json\s+index)\b", 7.0),
            (r"\b(?:regexp_like|regexp_replace|regexp_substr|regexp_instr|regexp_count|regexp_matches|regexp_split_to_table)\b", 7.0),
            (r"\b(?:edit_distance|edit_distance_similarity|jaro_winkler|soundex)\b", 7.0),
            (r"\b(?:columnstore|temporal\s+table|system_versioning|in-memory\s+oltp|memory_optimized|graph\s+table|\bmatch\s*\(|create\s+sequence|partition\s+function|partition\s+scheme)\b", 6.5),
            (r"\b(?:window\s+function|over\s*\(|row_number|rank\s*\(|dense_rank|lag\s*\(|lead\s*\(|common\s+table\s+expression|\bcte\b|stored\s+procedure|table-valued\s+function|scalar\s+function|try\s*\.\.\.\s*catch|begin\s+try|xact_abort)\b", 5.5),
            (r"\b(?:github\s+copilot|copilot\s+in\s+fabric|instruction\s+file|\.instructions\.md|copilot-instructions|mcp\s+server)\b", 6.0),
        ],
    )

    best_area = max(scores, key=lambda k: (scores[k], k == 1))
    if scores[best_area] == 0.0:
        best_area = 1
    return best_area, DP_800_SKILL_AREAS[best_area]


def classify_pl_300_skill_area(q: dict[str, Any]) -> tuple[int, str]:
    """Deterministically map a PL-300 question to Microsoft's 4 official skill areas."""
    _, preamble, prompt = bsg.split_question_text(q.get("question_text", ""))
    choices_txt = " ".join(
        (c.get("text") or "") + " " + re.sub(r"<[^>]+>", " ", c.get("text_html") or "")
        for c in (q.get("choices") or [])
    )
    mv_txt = str(q.get("most_voted_answer") or "")
    comments_txt = " ".join((c.get("text") or "") for c in (q.get("comments") or [])[:2])
    primary = f"{prompt} {choices_txt} {mv_txt}".lower()
    secondary = comments_txt.lower()
    if not preamble:
        primary = f"{q.get('question_text', '')} {choices_txt} {mv_txt}".lower()

    scores: dict[int, float] = {1: 0.0, 2: 0.0, 3: 0.0, 4: 0.0}

    def _add(area: int, patterns: list[tuple[str, float]]) -> None:
        for pat, weight in patterns:
            if re.search(pat, primary, flags=re.IGNORECASE):
                scores[area] += weight
            elif re.search(pat, secondary, flags=re.IGNORECASE):
                scores[area] += weight * 0.35

    # Area 1: Prepare the data
    _add(
        1,
        [
            (r"\b(?:power\s+query|applied\s+steps|advanced\s+editor|m\s+code|table\.|query\s+folding|enable\s+load|reference\s+query|duplicate\s+query)\b", 6.5),
            (r"\b(?:column\s+quality|column\s+distribution|column\s+profile|data\s+profiling|data\s+preview|replace\s+values|remove\s+duplicates|remove\s+errors)\b", 6.0),
            (r"\b(?:unpivot|pivot\s+column|merge\s+queries|append\s+queries|split\s+column|group\s+by|transpose|promote\s+headers|data\s+type|locale)\b", 5.5),
            (r"\b(?:storage\s+mode|directquery|import\s+mode|dual\s+mode|composite\s+model|privacy\s+level|data\s+source\s+settings|parameters?\s+in\s+power\s+query|native\s+database\s+query)\b", 5.5),
        ],
    )

    # Area 2: Model the data
    _add(
        2,
        [
            (r"\b(?:dax|calculate\s*\(|calculatetable|sameperiodlastyear|dateadd|totalytd|datesytd|parallelperiod|all\s*\(|allexcept|allselected|filter\s*\(|related\s*\(|relatedtable|userelationship|crossfilter|sumx|averagex|rankx|summarize|addcolumns|divide\s*\(|coalesce|selectedvalue|hasonevalue|var\s+\w+\s*=)\b", 7.0),
            (r"\b(?:star\s+schema|snowflake\s+schema|fact\s+table|dimension\s+table|role-playing|cardinality|many-to-many|one-to-many|cross-filter\s+direction|both\s+directions|active\s+relationship|inactive\s+relationship|bridge\s+table|date\s+table|mark\s+as\s+date\s+table)\b", 6.5),
            (r"\b(?:performance\s+analyzer|dax\s+studio|vertipaq|columnstore|aggregations?|incremental\s+refresh|rangestart|rangeend|query\s+reduction|calculated\s+column|calculated\s+table|quick\s+measure|hierarchy|summarization|sort\s+by\s+column|display\s+folder|format\s+string)\b", 5.5),
        ],
    )

    # Area 3: Visualize and analyze the data
    _add(
        3,
        [
            (r"\b(?:bookmark|selection\s+pane|drill-?through|drill-?down|sync\s+slicers?|report\s+tooltip|tooltip\s+page|edit\s+interactions|button\s+action|page\s+navigation|mobile\s+layout|tab\s+order|alt\s+text|accessibility|report\s+theme)\b", 6.5),
            (r"\b(?:key\s+influencers|decomposition\s+tree|q&a\s+visual|smart\s+narrative|anomaly\s+detection|forecasting|clustering|trend\s+line|reference\s+line|analytics\s+pane|scatter\s+chart|waterfall|ribbon\s+chart|treemap|funnel|gauge|kpi\s+visual|matrix\s+visual|stacked\s+column|conditional\s+formatting|small\s+multiples|field\s+parameters?)\b", 6.0),
            (r"\b(?:paginated\s+report|report\s+builder|pin\s+(?:to\s+a\s+)?dashboard|dashboard\s+tile|data\s+alert|quick\s+insights|analyze\s+in\s+excel|export\s+to\s+powerpoint|pdf)\b", 5.5),
        ],
    )

    # Area 4: Manage and secure Power BI
    _add(
        4,
        [
            (r"\b(?:row-level\s+security|\brls\b|object-level\s+security|\bols\b|userprincipalname|username\s*\(|manage\s+roles|view\s+as|dynamic\s+rls|sensitivity\s+label|microsoft\s+purview|endorsement|promoted|certified\s+dataset|data\s+protection)\b", 7.0),
            (r"\b(?:workspace\s+role|admin\s+role|member\s+role|contributor\s+role|viewer\s+role|power\s+bi\s+app|audience|deployment\s+pipeline|scheduled\s+refresh|on-premises\s+data\s+gateway|personal\s+gateway|standard\s+gateway|gateway\s+cluster|data\s+source\s+credential|oauth2|single\s+sign-on|\bsso\b|subscriptions?)\b", 6.5),
            (r"\b(?:build\s+permission|reshare|share\s+a\s+(?:report|dashboard|semantic\s+model)|usage\s+metrics|lineage\s+view|impact\s+analysis|tenant\s+setting|audit\s+log|semantic\s+model\s+settings|xmla\s+endpoint|premium\s+per\s+user|pro\s+license)\b", 5.5),
        ],
    )

    best_area = max(scores, key=lambda k: (scores[k], k == 2))
    if scores[best_area] == 0.0:
        best_area = 1
    return best_area, PL_300_SKILL_AREAS[best_area]


def classify_az_900_skill_area(q: dict[str, Any]) -> tuple[int, str]:
    """Deterministically map an AZ-900 question to Microsoft's 3 official skill areas."""
    _, preamble, prompt = bsg.split_question_text(q.get("question_text", ""))
    choices_txt = " ".join(
        (c.get("text") or "") + " " + re.sub(r"<[^>]+>", " ", c.get("text_html") or "")
        for c in (q.get("choices") or [])
    )
    mv_txt = str(q.get("most_voted_answer") or "")
    comments_txt = " ".join((c.get("text") or "") for c in (q.get("comments") or [])[:2])
    primary = f"{prompt} {choices_txt} {mv_txt}".lower()
    secondary = comments_txt.lower()
    if not preamble:
        primary = f"{q.get('question_text', '')} {choices_txt} {mv_txt}".lower()

    scores: dict[int, float] = {1: 0.0, 2: 0.0, 3: 0.0}

    def _add(area: int, patterns: list[tuple[str, float]]) -> None:
        for pat, weight in patterns:
            if re.search(pat, primary, flags=re.IGNORECASE):
                scores[area] += weight
            elif re.search(pat, secondary, flags=re.IGNORECASE):
                scores[area] += weight * 0.35

    # Area 1: Describe cloud concepts
    _add(
        1,
        [
            (r"\b(?:capex|opex|capital\s+expenditure|operational\s+expenditure|consumption-based|fixed\s+cost|pay-as-you-go|economies\s+of\s+scale)\b", 7.0),
            (r"\b(?:iaas|paas|saas|infrastructure\s+as\s+a\s+service|platform\s+as\s+a\s+service|software\s+as\s+a\s+service|shared\s+responsibility)\b", 7.0),
            (r"\b(?:public\s+cloud|private\s+cloud|hybrid\s+cloud|multi-?cloud|cloud\s+computing|serverless\s+computing\s+benefit)\b", 6.5),
            (r"\b(?:high\s+availability|scalability|elasticity|vertical\s+scaling|horizontal\s+scaling|fault\s+tolerance|disaster\s+recovery|reliability|predictability|agility|manageability|scale\s+up|scale\s+out)\b", 6.0),
        ],
    )

    # Area 2: Describe Azure architecture and services
    _add(
        2,
        [
            (r"\b(?:availability\s+zone|region\s+pair|paired\s+region|sovereign\s+region|geography|resource\s+group|management\s+group|azure\s+subscription|azure\s+hierarchy|datacenter)\b", 6.5),
            (r"\b(?:virtual\s+machine|vm\s+scale\s+set|virtual\s+desktop|azure\s+container\s+instance|\baci\b|azure\s+kubernetes|\baks\b|container\s+apps|app\s+service|azure\s+functions|logic\s+apps|vnet|virtual\s+network|subnet|vpn\s+gateway|expressroute|private\s+endpoint|public\s+ip|network\s+security\s+group|\bnsg\b|azure\s+dns|azure\s+bastion|load\s+balancer)\b", 6.5),
            (r"\b(?:blob\s+storage|azure\s+files|queue\s+storage|table\s+storage|disk\s+storage|storage\s+account|hot\s+tier|cool\s+tier|cold\s+tier|archive\s+tier|\blrs\b|\bzrs\b|\bgrs\b|\bgzrs\b|\bra-grs\b|azcopy|storage\s+explorer|data\s+box|azure\s+file\s+sync)\b", 6.5),
            (r"\b(?:microsoft\s+entra|azure\s+ad|active\s+directory|multi-factor|\bmfa\b|single\s+sign-on|\bsso\b|conditional\s+access|zero\s+trust|defense\s+in\s+depth|defender\s+for\s+cloud|ddos\s+protection|azure\s+firewall|key\s+vault|external\s+id|b2c|b2b)\b", 6.5),
        ],
    )

    # Area 3: Describe Azure management and governance
    _add(
        3,
        [
            (r"\b(?:pricing\s+calculator|tco\s+calculator|total\s+cost\s+of\s+ownership|cost\s+management|azure\s+budget|resource\s+tag|tags?|reserved\s+instance|spot\s+vm|savings\s+plan|azure\s+hybrid\s+benefit|billing|sla\b|service-level\s+agreement|composite\s+sla)\b", 7.0),
            (r"\b(?:azure\s+policy|initiative|resource\s+lock|read-only\s+lock|cannotdelete|canNotDelete|rbac|role-based\s+access|microsoft\s+purview|service\s+trust\s+portal|compliance\s+manager|azure\s+blueprints?|landing\s+zone|cloud\s+adoption\s+framework|caf|privacy\s+statement)\b", 7.0),
            (r"\b(?:azure\s+portal|cloud\s+shell|azure\s+cli|azure\s+powershell|azure\s+arc|azure\s+resource\s+manager|\barm\b\s+template|bicep|infrastructure\s+as\s+code|\biac\b|azure\s+advisor|service\s+health|resource\s+health|azure\s+monitor|log\s+analytics|application\s+insights|activity\s+log)\b", 6.5),
        ],
    )

    best_area = max(scores, key=lambda k: (scores[k], k == 2))
    if scores[best_area] == 0.0:
        best_area = 2
    return best_area, AZ_900_SKILL_AREAS[best_area]


def classify_generic_skill_area(q: dict[str, Any], skill_map: dict[int, str]) -> tuple[int, str]:
    """Classify a single-topic ('Exam A') or overflow-topic question into one of
    its official Microsoft Learn ``skill_map`` areas using domain & label tokens.
    """
    exam = (q.get("exam") or "").lower()
    _, preamble, prompt = bsg.split_question_text(q.get("question_text", ""))
    choices_txt = " ".join(
        (c.get("text") or "") + " " + re.sub(r"<[^>]+>", " ", c.get("text_html") or "")
        for c in (q.get("choices") or [])
    )
    mv_txt = str(q.get("most_voted_answer") or "")
    body = f"{prompt or q.get('question_text', '')} {choices_txt} {mv_txt}".lower()

    # Dedicated high-precision classifiers for flat 'Exam A' exams
    if exam == "ai-901":
        foundry_impl = bool(
            re.search(
                r"\b(?:foundry|agent|studio|playground|deploy|endpoint|sdk|python|api|key|rag|index|"
                r"content\s+understanding|document\s+intelligence|ai\s+search|speech\s+studio|vision\s+studio|"
                r"language\s+studio|prompt\s+flow|evaluation|content\s+safety|guardrail)\b",
                body,
            )
        )
        area = 2 if foundry_impl and 2 in skill_map else 1
        return area, skill_map[area]

    if exam == "dp-900":
        scores_dp900 = {
            2: len(re.findall(r"\b(?:sql\s+database|sql\s+managed\s+instance|sql\s+server\s+on\s+azure|postgresql|mysql|mariadb|relational|foreign\s+key|primary\s+key|normalization|\bview\b|stored\s+procedure|clustered\s+index|t-sql)\b", body)),
            3: len(re.findall(r"\b(?:cosmos\s+db|blob\s+storage|table\s+storage|azure\s+files|data\s+lake\s+storage|adls|nosql|non-relational|gremlin|cassandra|mongodb|key-value|column-family|document\s+database)\b", body)),
            4: len(re.findall(r"\b(?:power\s+bi|synapse|fabric|databricks|data\s+factory|hdinsight|stream\s+analytics|data\s+warehouse|\betl\b|\belt\b|paginated\s+report|dashboard|treemap|scatter\s+chart|bar\s+chart|real-time\s+analytics|onelake|lakehouse)\b", body)),
            1: len(re.findall(r"\b(?:oltp|olap|batch\s+processing|stream\s+processing|transactional|analytical|data\s+engineer|database\s+administrator|data\s+analyst|structured\s+data|semi-structured|unstructured|read-only)\b", body)),
        }
        best = max(scores_dp900, key=lambda k: (scores_dp900[k], k == 1))
        return best, skill_map[best]

    if exam == "sc-500":
        scores_sc500 = {
            1: len(re.findall(r"\b(?:entra|conditional\s+access|managed\s+identity|rbac|pim|privileged\s+identity|azure\s+policy|key\s+vault|app\s+registration|service\s+principal|workload\s+identity|oauth)\b", body)),
            2: len(re.findall(r"\b(?:storage\s+account|blob|sql|cosmos|private\s+endpoint|nsg|network\s+security\s+group|azure\s+firewall|waf|ddos|vnet|virtual\s+network|sas\s+token|cmk|encryption)\b", body)),
            3: len(re.findall(r"\b(?:aks|kubernetes|container\s+apps|container\s+registry|\bacr\b|app\s+service|virtual\s+machine|\bvm\b|just-in-time|defender\s+for\s+containers|defender\s+for\s+servers|foundry|ai\s+workload|prompt\s+shield)\b", body)),
            4: len(re.findall(r"\b(?:defender\s+for\s+cloud|sentinel|secure\s+score|log\s+analytics|azure\s+monitor|kql|alert|attack\s+path|cloud\s+security\s+posture|cspm|regulatory\s+compliance)\b", body)),
        }
        best = max(scores_sc500, key=lambda k: (scores_sc500[k], k == 4))
        return best, skill_map[best]

    if exam == "ab-410":
        scores_ab410 = {
            1: len(re.findall(r"\b(?:dataverse|security\s+role|environment|alm|solution\s+layer|managed\s+solution|business\s+unit|column-level|connection\s+reference|environment\s+variable)\b", body)),
            2: len(re.findall(r"\b(?:canvas\s+app|model-driven|power\s+fx|copilot\s+control|custom\s+page|pcf|component\s+framework|copilot\s+studio|agent|generative|prompt\s+builder|ai\s+builder)\b", body)),
            3: len(re.findall(r"\b(?:power\s+automate|cloud\s+flow|desktop\s+flow|business\s+rule|plug-in|custom\s+connector|webhook|approval|trigger|expression)\b", body)),
        }
        best = max(scores_ab410, key=lambda k: (scores_ab410[k], k == 2))
        return best, skill_map[best]

    best_id = min(skill_map)
    best_score = -1.0
    q_words = set(re.findall(r"[a-z0-9]{4,}", body)) - STOPWORDS
    for s_id, s_lbl in sorted(skill_map.items()):
        lbl_words = set(re.findall(r"[a-z0-9]{4,}", s_lbl.lower())) - STOPWORDS
        score = float(len(q_words & lbl_words))
        if score > best_score:
            best_score = score
            best_id = s_id
    return best_id, skill_map[best_id]


def detect_case_study_group(q: dict[str, Any]) -> tuple[str | None, str | None]:
    """Return ``(case_study_id, case_study_title)`` if ``q`` is a case study."""
    _, preamble, _ = bsg.split_question_text(q.get("question_text", ""))
    if not preamble:
        return None, None
    exam = (q.get("exam") or "").lower()
    m = re.search(
        r"\b(Contoso(?:,\s*Ltd\.?)?|Fabrikam(?:\s+Inc\.?)?|Litware(?:,\s*Inc\.?)?|Tailspin\s+Toys|Northwind\s+Traders|Wide\s+World\s+Importers|Adatum(?:\s+Corporation)?|Relecloud|Tailwind\s+Traders|Proseware(?:,\s*Inc\.?)?|Adventure\s+Works|Alpine\s+Ski\s+House|Humongous\s+Insurance|Woodgrove\s+Bank|Margie'?s\s+Travel)\b",
        preamble,
    )
    if m:
        raw_company = m.group(1).rstrip(".")
        if "Contoso" in raw_company and "health provider" in preamble.lower():
            return f"{exam}-contoso-health", "Contoso Health"
        slug = re.sub(r"[^a-z0-9]+", "-", raw_company.lower()).strip("-")
        return f"{exam}-{slug}", raw_company
    return f"{exam}-case-study-{q.get('topic', 1)}", "Case Study"


def _extract_community_note(q: dict[str, Any]) -> tuple[str | None, dict[str, Any] | None]:
    """Select the strongest relevant community answer/note for a non-MCQ question."""
    comments = q.get("comments") or []
    if not comments:
        return None, None

    _, _, prompt = bsg.split_question_text(q.get("question_text", ""))
    q_tokens = {
        tok
        for tok in re.findall(r"[a-z0-9_]{4,}", (prompt + " " + q.get("question_text", "")).lower())
        if tok not in STOPWORDS
    }

    best_comment: dict[str, Any] | None = None
    best_score = -1.0
    best_confidence = "community_note"

    for c in comments:
        raw_text = html.unescape(c.get("text") or "").strip()
        if len(raw_text) < 8:
            continue
        low = raw_text.lower()
        if META_CHATTER_RE.search(low):
            continue
        if low in {"correct", "agree", "thanks", "thank you", "yes", "no"}:
            continue
        if raw_text.endswith("?") and "→" not in raw_text and "=>" not in raw_text and ":" not in raw_text:
            continue

        upvotes = int(c.get("upvotes") or 0)
        hv = "Highly Voted" in (c.get("badges") or [])
        c_tokens = set(re.findall(r"[a-z0-9_]{4,}", low)) - STOPWORDS
        overlap = len(q_tokens & c_tokens)

        has_structure = bool(
            re.search(
                r"(?:→|=>|->|\b(?:box|statement|pipeline|slot|step)\s*\d+\s*:|^\s*\d+[.)]\s+|^\s*[YN]{3,5}\b|\banswer\s*:?)",
                raw_text,
                flags=re.IGNORECASE | re.MULTILINE,
            )
        )

        # Reject off-topic comments that have zero domain overlap AND no structured slot mapping
        if overlap == 0 and not has_structure:
            continue

        score = upvotes * 3.0 + (20.0 if hv else 0.0) + (12.0 if has_structure else 0.0) + min(overlap * 2.5, 20.0)
        if low.startswith("i think"):
            score -= 6.0

        if score > best_score:
            best_score = score
            best_comment = c
            best_confidence = "consensus" if (upvotes >= 2 or hv) else "community_note"

    if best_comment is None or best_score <= 0:
        return None, None

    formatted = bma._format_answer(best_comment.get("text") or "")
    if not formatted:
        return None, None
    meta = {
        "comment_id": best_comment.get("comment_id"),
        "upvotes": int(best_comment.get("upvotes") or 0),
        "confidence": best_confidence,
        "pattern": "ai_community_enrichment",
    }
    return formatted, meta


def enrich_exam_records(exam: str, records: list[dict[str, Any]]) -> dict[str, int]:
    stats = Counter()
    if exam in ("dp-600", "dp-700"):
        return dict(stats)
    skill_map = bsg.SKILL_AREA_LABELS.get(exam, {})
    distinct_topics = {int(q.get("topic") or 0) for q in records}
    has_multi_domain_topics = len(distinct_topics & set(skill_map.keys())) >= 2
    for q in records:
        # 1. Unescape HTML entities in existing most_voted_answer
        mv = q.get("most_voted_answer")
        if isinstance(mv, str) and ("&" in mv):
            unescaped = bma.unescape_clean(mv)
            if unescaped != mv:
                q["most_voted_answer"] = unescaped
                stats["unescaped_answers"] += 1

        # 1b. Apply curated MCQ consensus overrides when legacy threads lack voter badges
        qid = str(q.get("question_id") or "")
        if q.get("choices") and not q.get("correct_answers") and qid in CURATED_MCQ_ANSWERS:
            ans_letters = CURATED_MCQ_ANSWERS[qid]
            q["correct_answers"] = list(ans_letters)
            q["most_voted_answer"] = "".join(ans_letters)
            for ch in q["choices"]:
                ch["correct"] = ch.get("letter", "").upper() in ans_letters
            stats["curated_mcq"] += 1

        # 2. Skill area classification
        if exam == "ai-103":
            area_id, area_label = classify_ai_103_skill_area(q)
        elif exam == "ai-300":
            t = int(q.get("topic") or 2)
            area_id = t if t in AI_300_SKILL_AREAS else 2
            area_label = AI_300_SKILL_AREAS[area_id]
        elif exam == "ai-500":
            t = int(q.get("topic") or 1)
            area_id = t if t in AI_500_SKILL_AREAS else 1
            area_label = AI_500_SKILL_AREAS[area_id]
        elif exam == "dp-800":
            t = int(q.get("topic") or 0)
            if has_multi_domain_topics and t in DP_800_SKILL_AREAS:
                area_id, area_label = t, DP_800_SKILL_AREAS[t]
            else:
                area_id, area_label = classify_dp_800_skill_area(q)
        elif exam == "pl-300":
            area_id, area_label = classify_pl_300_skill_area(q)
        elif exam == "az-900":
            area_id, area_label = classify_az_900_skill_area(q)
        elif skill_map:
            t = int(q.get("topic") or 0)
            if has_multi_domain_topics and t in skill_map:
                area_id, area_label = t, skill_map[t]
            else:
                area_id, area_label = classify_generic_skill_area(q, skill_map)
        else:
            continue

        q["skill_area"] = area_id
        q["skill_area_label"] = area_label
        stats[f"skill_{area_id}"] += 1

        # 3. Case study group metadata
        cs_id, cs_title = detect_case_study_group(q)
        if cs_id and cs_title:
            q["case_study_id"] = cs_id
            q["case_study_title"] = cs_title
            stats["case_studies"] += 1

        # 4. Backfill remaining non-MCQ answers from substantive comments
        if not q.get("choices") and not q.get("most_voted_answer") and not (q.get("answer_exhibits") and q.get("most_voted_answer")):
            note, meta = _extract_community_note(q)
            if note and meta:
                q["most_voted_answer"] = note
                q["_backfill_source"] = meta
                stats["backfilled_non_mcq"] += 1
            else:
                stats["still_missing_non_mcq"] += 1

    return dict(stats)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Write enriched records back to data/*.json")
    parser.add_argument(
        "--exams",
        nargs="+",
        default=[item["slug"] for item in bsg.EXAM_CATALOG if item["slug"] not in ("dp-600", "dp-700")],
        help="Exam slugs to enrich (defaults to all non-legacy catalog exams)",
    )
    args = parser.parse_args()

    for exam in [e.lower() for e in args.exams]:
        path = DATA_DIR / f"{exam}.json"
        if not path.exists():
            continue
        records = json.loads(path.read_text(encoding="utf-8"))
        stats = enrich_exam_records(exam, records)
        print(f"{exam.upper()}: {stats}")
        if args.apply:
            tmp = path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
            tmp.replace(path)
            jsonl_path = path.with_suffix(".jsonl")
            jsonl_tmp = path.with_suffix(".jsonl.tmp")
            jsonl_tmp.write_text(
                "\n".join(json.dumps(rec, ensure_ascii=False) for rec in records) + "\n",
                encoding="utf-8",
            )
            jsonl_tmp.replace(jsonl_path)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
