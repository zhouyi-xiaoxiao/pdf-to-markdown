#!/usr/bin/env python3
"""Build the static benchmark site from repository evidence.

Every displayed benchmark number is read from the published CSV artifacts. The
builder intentionally has no network dependency and writes only under docs/.
"""
from __future__ import annotations

import csv
import datetime as dt
import html
import json
import re
import shutil
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
ASSETS = DOCS / "assets"
DATASETS = DOCS / "datasets"
DOCS_Q = DOCS / "questions"
QUESTIONS = ROOT / "questions"

REPO_HTTP = "https://github.com/jiyouhai/pdf-to-markdown"
AUTHOR_URL = "https://zhouyixiaoxiao.com/"
CANONICAL_HOME = "https://zhouyi-xiaoxiao.github.io/pdf-to-markdown/"

PARSER_ORDER = ["textin", "md_mathpix", "md_marker", "Reducto", "own tool"]
PARSER_LABELS = {
    "textin": "TextIn",
    "md_mathpix": "Mathpix (md_mathpix)",
    "md_marker": "Marker (md_marker)",
    "Reducto": "Reducto",
    "own tool": "Internal tool",
}
PARSER_SHORT = {
    "textin": "TextIn",
    "md_mathpix": "Mathpix",
    "md_marker": "Marker",
    "Reducto": "Reducto",
    "own tool": "Internal tool",
}

# These are editorial readings of the repository's stable document IDs. The raw
# ID remains visible beside every title for reproducibility.
DOC_TITLES = {
    "23-0323_ego_stx4500_stx4500-fc_stringtrimmer_manual_en": "EGO STX4500 string trimmer manual",
    "FEIER": "FEIER product manual",
    "Hanwha_Integration_Guide": "Hanwha integration guide",
    "SSA1200_EGO_SNOW-SHOVEL-ATTACHMENT_22-0519_EXPLOSION-DIAGRAM_VERSION-A": "EGO snow-shovel attachment explosion diagram",
    "TP-MVD8MV2-rotated": "TP-MVD8MV2 technical manual",
    "ego_accessory_compatibility_matrix": "EGO accessory compatibility matrix",
    "feier_start_100_manual": "FEIER Start 100 manual",
    "ihealth_bg5": "iHealth BG5 blood glucose monitor manual",
    "zt4200s_ego_zero-turn-riding-mower_version-a": "EGO ZT4200S zero-turn riding mower manual",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def pct(value: str | float, digits: int = 1) -> str:
    return f"{float(value) * 100:.{digits}f}%"


def dec(value: str | float) -> str:
    return f"{float(value):.2f}"


def slug_title(doc_id: str) -> str:
    return DOC_TITLES.get(doc_id, re.sub(r"[_-]+", " ", doc_id).strip().title())


def question_count(doc_id: str) -> int:
    path = QUESTIONS / doc_id / "questions.jsonl"
    if not path.exists():
        path = DOCS_Q / f"{doc_id}.jsonl"
    if not path.exists():
        return 0
    return sum(1 for line in path.read_text(encoding="utf-8", errors="ignore").splitlines() if line.strip())


def mirror_questions(doc_ids: Iterable[str]) -> dict[str, int]:
    DOCS_Q.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    for doc_id in doc_ids:
        source = QUESTIONS / doc_id / "questions.jsonl"
        target = DOCS_Q / f"{doc_id}.jsonl"
        # Keep an existing published mirror byte-for-byte stable. The builder
        # only fills a missing artifact, which avoids needless formatting churn.
        if source.exists() and not target.exists():
            shutil.copyfile(source, target)
        counts[doc_id] = question_count(doc_id)
    return counts


def relative_pdf(doc_id: str) -> str:
    return f"../pdfs/{doc_id}.pdf"


def metadata(title: str, canonical: str, description: str) -> str:
    ld = {
        "@context": "https://schema.org",
        "@type": "SoftwareSourceCode",
        "name": title,
        "description": description,
        "url": canonical,
        "codeRepository": REPO_HTTP,
        "author": {
            "@type": "Person",
            "@id": "https://zhouyixiaoxiao.com/#person",
            "name": "Zhouyi Xiaoxiao",
            "alternateName": ["Xiaoxiao Zhouyi", "周易潇潇"],
            "url": AUTHOR_URL,
            "sameAs": [
                "https://github.com/zhouyi-xiaoxiao",
                "https://www.linkedin.com/in/zhouyixiaoxiao/",
                "https://x.com/xiaoxiaozhouyi",
                "https://research-information.bris.ac.uk/en/persons/xiaoxiao-zhouyi/",
                AUTHOR_URL,
            ],
        },
    }
    return f"""  <link rel=\"canonical\" href=\"{esc(canonical)}\"/>\n  <meta name=\"description\" content=\"{esc(description)}\"/>\n  <meta property=\"og:type\" content=\"website\"/>\n  <meta property=\"og:title\" content=\"{esc(title)}\"/>\n  <meta property=\"og:description\" content=\"{esc(description)}\"/>\n  <meta property=\"og:url\" content=\"{esc(canonical)}\"/>\n  <meta property=\"og:site_name\" content=\"PDF-to-Markdown Evaluation\"/>\n  <meta name=\"twitter:card\" content=\"summary\"/>\n  <meta name=\"twitter:title\" content=\"{esc(title)}\"/>\n  <meta name=\"twitter:description\" content=\"{esc(description)}\"/>\n  <script type=\"application/ld+json\">{json.dumps(ld, ensure_ascii=False, separators=(",", ":"))}</script>"""


def layout_head(title: str, stylesheet: str, canonical: str, description: str) -> str:
    return f"""<!doctype html>
<html lang=\"en\">
<head>
  <meta charset=\"utf-8\"/>
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"/>
  <title>{esc(title)}</title>
  <link rel=\"stylesheet\" href=\"{stylesheet}\"/>
  <link rel=\"icon\" href=\"{stylesheet.replace('style.css', 'favicon.svg')}\" type=\"image/svg+xml\"/>
{metadata(title, canonical, description)}
</head>"""


def common_header(home_href: str = "./index.html") -> str:
    return f"""<header class=\"site-header\">
  <div class=\"site-header-inner\">
    <a class=\"wordmark\" href=\"{home_href}\">PDF-to-Markdown <span>Evaluation</span></a>
    <span class=\"header-note\">Research archive · v1.0</span>
  </div>
</header>"""


def common_footer(home_href: str = "./index.html") -> str:
    return f"""<footer class=\"site-footer\">
  <div class=\"footer-inner\">
    <span>Prepared for reproducible document AI research.</span>
    <a href=\"{home_href}\">Return to benchmark</a>
  </div>
</footer>"""


def nav_links(prefix: str = "./") -> str:
    return f"""<nav class=\"text-links\" aria-label=\"Publication links\">
  <a href=\"{prefix}report.pdf\">Full Report (PDF)</a>
  <a href=\"{REPO_HTTP}\" target=\"_blank\" rel=\"noopener\">GitHub Repository</a>
  <a href=\"#methodology\">Methodology</a>
  <a href=\"#datasets\">Datasets</a>
  <a href=\"{AUTHOR_URL}\" target=\"_blank\" rel=\"noopener\">Zhouyi Xiaoxiao ↗</a>
</nav>"""


def build_overall_table(overall: list[dict[str, str]]) -> str:
    by_parser = {row["parser"]: row for row in overall}
    rows: list[str] = []
    for rank, parser in enumerate(PARSER_ORDER, start=1):
        row = by_parser[parser]
        proprietary = parser == "own tool"
        width = float(row["acc_mean"]) * 100
        badge = '<span class="badge badge-red">proprietary · non-reproducible</span>' if proprietary else '<span class="badge">August 2025 snapshot</span>'
        rows.append(f"""<tr>
  <th scope=\"row\"><span class=\"rank\">{rank:02d}</span><span class=\"parser-name\">{esc(PARSER_LABELS[parser])}</span>{badge}</th>
  <td><div class=\"metric-bar\"><span style=\"width:{width:.1f}%\"></span></div><strong class=\"metric-value\">{esc(row['acc_mean'])}</strong><small>{pct(row['acc_mean'])}</small></td>
  <td><strong>{esc(row['overconf_mean'])}</strong><small>{pct(row['overconf_mean'])}</small></td>
  <td>{esc(row['docs_won'])} / {esc(row['docs'])}</td>
  <td><span class=\"mono\">n = {esc(row['total_n'])}</span></td>
</tr>""")
    return """<div class="table-scroll" tabindex="0" aria-label="Scrollable overall parser leaderboard">
<table class="results-table leaderboard">
  <caption class="sr-only">Overall parser leaderboard from the August 2025 benchmark run</caption>
  <thead><tr><th scope="col">Parser</th><th scope="col">Mean accuracy <span class="th-note">exact</span></th><th scope="col">Overconfidence <span class="th-note">exact</span></th><th scope="col">Document wins</th><th scope="col">Evaluations</th></tr></thead>
  <tbody>""" + "".join(rows) + """</tbody>
</table>
</div>
<p class="table-note"><span class="badge badge-red">Internal tool</span> is the proprietary implementation and cannot be independently reproduced. Cloud and open-source parser versions are the versions recorded for the August 2025 benchmark snapshot.</p>"""


def build_matrix(pivot: list[dict[str, str]], winners: list[dict[str, str]], summary: list[dict[str, str]]) -> str:
    winner_by_doc = {row["doc_id"]: row for row in winners}
    summary_by_key = {(row["doc_id"], row["parser"]): row for row in summary}
    headers = "".join(f'<th scope="col" data-parser="{esc(parser)}">{esc(PARSER_SHORT[parser])}</th>' for parser in PARSER_ORDER)
    body: list[str] = []
    for row in pivot:
        doc_id = row["doc_id"]
        winner = winner_by_doc[doc_id]["best_parser"]
        cells: list[str] = []
        for parser in PARSER_ORDER:
            value = row[parser]
            detail = summary_by_key[(doc_id, parser)]
            cls = "winner" if parser == winner else ""
            aria = f"{PARSER_LABELS[parser]} accuracy {pct(value)}, overconfidence {pct(detail['overconf_rate'])}, 100 questions"
            cells.append(f'<td class="{cls}" data-parser="{esc(parser)}" data-label="{esc(PARSER_SHORT[parser])}" aria-label="{esc(aria)}"><strong>{dec(value)}</strong><span class="cell-percent">{pct(value)}</span><span class="cell-n">n = {esc(detail["n"])}</span></td>')
        body.append(f"""<tr data-doc-search=\"{esc(doc_id.lower() + ' ' + slug_title(doc_id).lower())}\">
  <th scope=\"row\"><a href=\"./datasets/{esc(doc_id)}.html\"><span>{esc(slug_title(doc_id))}</span><code>{esc(doc_id)}</code></a><small>Winner · {esc(PARSER_SHORT[winner])}</small></th>
  {''.join(cells)}
</tr>""")
    parser_options = "".join(f'<option value="{esc(parser)}">{esc(PARSER_LABELS[parser])}</option>' for parser in PARSER_ORDER)
    body_html = "".join(body)
    return f"""<div class=\"matrix-controls\">
  <div class=\"field\"><label for=\"matrix-search\">Filter documents</label><input id=\"matrix-search\" type=\"search\" placeholder=\"Search title or document ID\" autocomplete=\"off\"/></div>
  <div class=\"field\"><label for=\"parser-filter\">Show parser</label><select id=\"parser-filter\"><option value=\"all\">All parsers</option>{parser_options}</select></div>
</div>
<div class=\"table-scroll matrix-scroll\" tabindex=\"0\" aria-label=\"Scrollable parser and document matrix\">
<table class=\"results-table matrix\">
  <caption class=\"sr-only\">Accuracy by document and parser. Each cell contains 100 question evaluations.</caption>
  <thead><tr><th scope=\"col\">Document</th>{headers}</tr></thead>
  <tbody id=\"matrix-body\">{body_html}</tbody>
</table>
</div>
<p class=\"table-note\">Winner cells are highlighted in seal red. Accuracy is the pass rate at the 0.75 threshold. Overconfidence details are available on each document page.</p>"""


def build_document_cards(doc_ids: list[str], counts: dict[str, int]) -> str:
    cards: list[str] = []
    for doc_id in doc_ids:
        title = slug_title(doc_id)
        cards.append(f"""<article class=\"dataset-card\" data-dataset-search=\"{esc((title + ' ' + doc_id).lower())}\">
  <div class=\"dataset-card-top\"><span class=\"eyebrow\">Dataset</span><span class=\"mono\">{counts[doc_id]} questions</span></div>
  <h3>{esc(title)}</h3>
  <code class=\"doc-id\">{esc(doc_id)}</code>
  <div class=\"dataset-actions\"><a href=\"./datasets/{esc(doc_id)}.html\">View results</a><a href=\"./pdfs/{esc(doc_id)}.pdf\">PDF</a><a href=\"./questions/{esc(doc_id)}.jsonl\">Questions</a></div>
</article>""")
    return "".join(cards)


def build_home(overall: list[dict[str, str]], pivot: list[dict[str, str]], winners: list[dict[str, str]], summary: list[dict[str, str]], counts: dict[str, int]) -> str:
    doc_ids = [row["doc_id"] for row in pivot]
    total_q = sum(counts.values())
    description = "Reproducible PDF-to-Markdown parser benchmarks using retrieval question answering and rubric scoring."
    return f"""{layout_head('PDF-to-Markdown Evaluation', './assets/style.css', CANONICAL_HOME, description)}
<body>
{common_header()}
<main>
  <div class=\"status-strip\"><span>BENCHMARK SNAPSHOT · AUGUST 2025 · SITE REBUILT DEC 2026</span></div>
  <section class=\"hero editorial-wrap\" aria-labelledby=\"page-title\">
    <p class=\"kicker\">A reproducible evidence archive</p>
    <h1 id=\"page-title\">PDF-to-Markdown Evaluation</h1>
    <p class=\"abstract\">This benchmark measures downstream usefulness across 9 real-world PDFs and 100 questions per document, for 900 retrieval-QA evaluations across 5 parsers. It combines BM25 retrieval with rubric scoring to make parser quality auditable beyond visual fidelity.</p>
    {nav_links()}
    <div class=\"hero-facts\"><span><strong>9</strong> documents</span><span><strong>{total_q}</strong> questions</span><span><strong>5</strong> parsers</span><span><strong>100</strong> questions per cell</span></div>
  </section>

  <section class=\"section editorial-wrap\" id=\"results\" aria-labelledby=\"results-title\">
    <div class=\"section-heading\"><div><p class=\"kicker\">01 · Primary results</p><h2 id=\"results-title\">Overall parser leaderboard</h2></div><p class=\"section-dek\">Mean accuracy leads the reading. Overconfidence records wrong assertions when a system does not abstain.</p></div>
    {build_overall_table(overall)}
  </section>

  <section class=\"section editorial-wrap\" id=\"matrix\" aria-labelledby=\"matrix-title\">
    <div class=\"section-heading\"><div><p class=\"kicker\">02 · Document-level view</p><h2 id=\"matrix-title\">Parser × document matrix</h2></div><p class=\"section-dek\">Every cell is an exact pass rate for 100 questions. Select a parser or search a title to trace the result to its dataset page.</p></div>
    {build_matrix(pivot, winners, summary)}
  </section>

  <section class=\"section editorial-wrap two-col\" id=\"methodology\" aria-labelledby=\"method-title\">
    <div><p class=\"kicker\">03 · Provenance</p><h2 id=\"method-title\">Methodology &amp; grading</h2></div>
    <div class=\"prose\"><p>Each parser output is chunked at <strong>1,000 tokens</strong> with <strong>200-token overlap</strong>. BM25 retrieves the <strong>top 5</strong> chunks per question. An answer model (<code>gpt-4.1</code>) responds only from retrieved evidence, then a rubric judge (<code>o3-mini</code>) assigns an evidence-based semantic score.</p><p>The published score combines <strong>LLM-judged semantic scoring</strong> with deterministic fast rules. Exact matches pass directly. Numeric answers allow ±2% or <code>1e-6</code> absolute tolerance, and fuzzy matching passes at ≥90. Accuracy is the share of scores ≥<strong>0.75</strong>. Overconfidence is a wrong assertion where the prediction is not <code>NOT_FOUND</code>.</p><p class=\"limitations\"><strong>Limitations.</strong> The run reflects parser versions available in August 2025. LLM-as-a-judge introduces variance even with evidence-only prompts, and the nine-document mix is weighted toward product manuals, integration material, and technical diagrams.</p></div>
  </section>

  <section class=\"section editorial-wrap\" id=\"datasets\" aria-labelledby=\"datasets-title\">
    <div class=\"section-heading\"><div><p class=\"kicker\">04 · Source index</p><h2 id=\"datasets-title\">Document &amp; artifact index</h2></div><div class=\"field compact-field\"><label for=\"dataset-search\">Filter datasets</label><input id=\"dataset-search\" type=\"search\" placeholder=\"Search documents\" autocomplete=\"off\"/></div></div>
    <div class=\"dataset-grid\" id=\"dataset-grid\">{build_document_cards(doc_ids, counts)}</div>
  </section>
</main>
{common_footer()}
<script defer src=\"./assets/app.js\"></script>
</body>
</html>
"""


def build_dataset_page(doc_id: str, pivot_row: dict[str, str], winner: dict[str, str], summary: list[dict[str, str]], count: int) -> str:
    title = slug_title(doc_id)
    description = f"Benchmark results for {title} in the PDF-to-Markdown Evaluation."
    canonical = f"{CANONICAL_HOME}datasets/{doc_id}.html"
    summary_by_parser = {row["parser"]: row for row in summary if row["doc_id"] == doc_id}
    rows: list[str] = []
    for parser in PARSER_ORDER:
        s = summary_by_parser[parser]
        is_winner = parser == winner["best_parser"]
        badge = '<span class="badge badge-red">winner</span>' if is_winner else ''
        rows.append(f"""<tr class=\"{'winner-row' if is_winner else ''}\"><th scope=\"row\">{esc(PARSER_LABELS[parser])}{badge}</th><td><strong>{esc(pivot_row[parser])}</strong> <span class=\"muted\">({pct(pivot_row[parser])})</span></td><td><span class=\"mono\">{esc(s['overconf_rate'])}</span> <span class=\"muted\">({pct(s['overconf_rate'])})</span></td><td class=\"mono\">{esc(s['n'])}</td></tr>""")
    pdf_name = f"{doc_id}.pdf"
    return f"""{layout_head(f'{title} · PDF-to-Markdown Evaluation', '../assets/style.css', canonical, description)}
<body>
{common_header('../index.html')}
<main>
  <div class=\"editorial-wrap breadcrumb\"><a href=\"../index.html\">Benchmark</a><span>/</span><span>{esc(doc_id)}</span></div>
  <section class=\"hero editorial-wrap dataset-hero\" aria-labelledby=\"dataset-title\">
    <p class=\"kicker\">Dataset record · 100 questions</p>
    <h1 id=\"dataset-title\">{esc(title)}</h1>
    <code class=\"doc-id large\">{esc(doc_id)}</code>
    <p class=\"abstract small-abstract\">A document-level trace of the August 2025 retrieval-QA benchmark, with exact accuracy, overconfidence, and the source artifacts used for review.</p>
    <div class=\"dataset-actions prominent\"><a href=\"{relative_pdf(doc_id)}\">Open PDF</a><a href=\"../questions/{esc(doc_id)}.jsonl\">Question set ({count})</a><a href=\"{REPO_HTTP}/tree/main/docs/pdfs/{esc(pdf_name)}\" target=\"_blank\" rel=\"noopener\">PDF in GitHub ↗</a></div>
  </section>
  <section class=\"section editorial-wrap\" aria-labelledby=\"doc-results-title\">
    <div class=\"section-heading\"><div><p class=\"kicker\">Results</p><h2 id=\"doc-results-title\">Parser performance</h2></div><p class=\"section-dek\">The winning parser is {esc(PARSER_LABELS[winner['best_parser']])} at {esc(winner['best_acc'])} accuracy. Each row covers {count} questions.</p></div>
    <div class=\"table-scroll\" tabindex=\"0\" aria-label=\"Scrollable parser results for {esc(title)}\"><table class=\"results-table\"><caption class=\"sr-only\">Parser results for {esc(title)}</caption><thead><tr><th scope=\"col\">Parser</th><th scope=\"col\">Accuracy</th><th scope=\"col\">Overconfidence</th><th scope=\"col\">n</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
  </section>
  <section class=\"section editorial-wrap two-col\" aria-labelledby=\"artifacts-title\">
    <div><p class=\"kicker\">Artifacts</p><h2 id=\"artifacts-title\">Reproducibility record</h2></div>
    <div class=\"prose\"><p>The original PDF and question set are linked directly from this page. Parser outputs remain in the repository under <code>docs/md/</code>; the benchmark summary is generated from the published CSV evidence.</p><ul class=\"artifact-list\"><li><a href=\"{relative_pdf(doc_id)}\">{esc(pdf_name)}</a></li><li><a href=\"../questions/{esc(doc_id)}.jsonl\">{esc(doc_id)}.jsonl</a></li><li><a href=\"../report.pdf\">Full evaluation report (PDF)</a></li><li><a href=\"{REPO_HTTP}\" target=\"_blank\" rel=\"noopener\">Repository source ↗</a></li></ul></div>
  </section>
</main>
{common_footer('../index.html')}
</body>
</html>
"""


def main() -> None:
    overall = read_csv(ROOT / "new_table_overall_by_parser.csv")
    pivot = read_csv(ROOT / "new_table_acc_pivot.csv")
    winners = read_csv(ROOT / "new_table_per_doc_winners.csv")
    summary = read_csv(ROOT / "all_summary.csv")
    doc_ids = [row["doc_id"] for row in pivot]
    counts = mirror_questions(doc_ids)
    DATASETS.mkdir(parents=True, exist_ok=True)
    ASSETS.mkdir(parents=True, exist_ok=True)
    (DOCS / "index.html").write_text(build_home(overall, pivot, winners, summary, counts), encoding="utf-8")
    winner_by_doc = {row["doc_id"]: row for row in winners}
    pivot_by_doc = {row["doc_id"]: row for row in pivot}
    for doc_id in doc_ids:
        (DATASETS / f"{doc_id}.html").write_text(build_dataset_page(doc_id, pivot_by_doc[doc_id], winner_by_doc[doc_id], summary, counts[doc_id]), encoding="utf-8")
    print(f"Built {len(doc_ids)} dataset pages and mirrored {sum(counts.values())} questions.")


if __name__ == "__main__":
    main()
