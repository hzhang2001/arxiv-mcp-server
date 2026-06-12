from __future__ import annotations

import html
import re
import textwrap
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PAPERS_DIR = ROOT / "papers"
SOURCE_XML = PAPERS_DIR / "qc_2026_arxiv.xml"
OUT_HTML = PAPERS_DIR / "deep_analysis_readable_html" / "index_qc.html"

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "arxiv": "http://arxiv.org/schemas/atom",
    "opensearch": "http://a9.com/-/spec/opensearch/1.1/",
}

QUERY_DESCRIPTION = (
    'Title-level QC query: ti:"quantum computing" OR ti:"quantum computation" '
    'OR ti:"quantum computer(s)" OR ti:"quantum algorithm(s)" OR '
    'ti:"quantum circuit(s)" OR ti:"quantum gate(s)" OR '
    'ti:"quantum error correction" OR ti:"fault-tolerant quantum" OR '
    'ti:"fault tolerant quantum" OR ti:"quantum processor(s)" OR '
    'ti:"quantum machine learning" OR ti:qaoa OR ti:vqe OR ti:nisq; '
    "submittedDate 2026-01-01 through 2026-06-12."
)


STYLE = """
:root{
  --bg:#f4f6f8;--paper:#fff;--ink:#1d2733;--muted:#607086;--line:#d8e0e8;
  --blue:#155c92;--blue2:#e8f3fb;--green:#2d6d5f;--green2:#eaf6ef;
  --orange:#8b5a12;--orange2:#fff4df;--red:#9d3241;--red2:#fff0f2;
  --violet:#5d4a92;--violet2:#f0eef9;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.58 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}
a{color:var(--blue);text-decoration:none}a:hover{text-decoration:underline}
.shell{max-width:1440px;margin:0 auto;padding:24px;display:grid;grid-template-columns:300px minmax(0,1fr);gap:24px}
.side{position:sticky;top:20px;align-self:start;background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:16px;box-shadow:0 8px 22px rgba(29,39,51,.06)}
.side h2{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin:0 0 10px}
.side a,.side button{display:block;width:100%;text-align:left;border:0;background:transparent;color:var(--blue);font:inherit;font-size:14px;padding:7px 0;border-bottom:1px solid #edf1f5;cursor:pointer}
.side button.active{font-weight:800;color:var(--ink)}
.side .count{color:var(--muted);font-size:12px;float:right}
main{min-width:0}
.panel{background:var(--paper);border:1px solid var(--line);border-radius:8px;box-shadow:0 12px 34px rgba(29,39,51,.07);overflow:hidden;margin-bottom:18px}
header{padding:34px 42px;background:#fff;border-bottom:1px solid var(--line)}
.eyebrow{font-size:12px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:var(--blue);margin-bottom:8px}
h1{font-size:32px;line-height:1.16;margin:0 0 12px;letter-spacing:0}
h2{font-size:22px;color:var(--blue);margin:0 0 14px;letter-spacing:0}
h3{font-size:17px;margin:18px 0 8px;letter-spacing:0}
p{margin:0 0 11px}.muted{color:var(--muted)}
section{padding:26px 42px;border-bottom:1px solid var(--line)}section:last-child{border-bottom:0}
.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}.grid.two{grid-template-columns:repeat(2,minmax(0,1fr))}
.metric,.card{border:1px solid var(--line);border-radius:8px;background:#fff;padding:14px 16px}
.metric strong{display:block;font-size:24px;line-height:1.1}.metric span{color:var(--muted);font-size:13px}
.blue{background:var(--blue2);border-color:#bfd8ed}.green{background:var(--green2);border-color:#b9ddce}.orange{background:var(--orange2);border-color:#efd0a0}.red{background:var(--red2);border-color:#efbdc5}.violet{background:var(--violet2);border-color:#d2cbea}
.tag{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:2px 8px;margin:3px 5px 3px 0;background:#fff;color:var(--muted);font-size:12px}
.controls{display:grid;grid-template-columns:minmax(220px,1fr) 180px 180px;gap:10px;margin-top:14px}
input,select{width:100%;border:1px solid var(--line);border-radius:7px;padding:9px 10px;background:#fff;color:var(--ink);font:inherit}
.paper-list{padding:0}.paper-card{padding:18px 42px;border-bottom:1px solid var(--line);display:grid;grid-template-columns:120px minmax(0,1fr);gap:18px}
.paper-card:last-child{border-bottom:0}.date{color:var(--muted);font-size:13px}.pid{font-weight:800}.paper-title{font-size:17px;font-weight:800;line-height:1.28;margin:0 0 8px}
.rowmeta{font-size:13px;color:var(--muted);margin-bottom:9px}.claim{margin-bottom:9px}.signals{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:10px}
.signals div{border:1px solid var(--line);border-radius:8px;padding:10px 12px;background:#fbfcfd}
.signals strong{display:block;font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin-bottom:4px}
.hidden{display:none!important}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{text-align:left;vertical-align:top;padding:9px 10px;border-bottom:1px solid var(--line)}th{background:#f0f4f7}
.bar{height:8px;background:#e6ecf2;border-radius:99px;overflow:hidden;margin-top:6px}.bar span{display:block;height:100%;background:var(--blue)}
@media(max-width:980px){.shell{grid-template-columns:1fr;padding:12px}.side{position:static}.grid,.grid.two,.controls{grid-template-columns:1fr}header,section,.paper-card{padding:22px}.paper-card{grid-template-columns:1fr}.signals{grid-template-columns:1fr}h1{font-size:27px}}
"""

SCRIPT = """
const state = {theme:'all', q:'', category:'all', sort:'date'};
const cards = Array.from(document.querySelectorAll('.paper-card'));
const count = document.getElementById('visibleCount');
function applyFilters(){
  state.q = document.getElementById('searchBox').value.trim().toLowerCase();
  state.category = document.getElementById('categoryFilter').value;
  state.sort = document.getElementById('sortFilter').value;
  let visible = 0;
  cards.forEach(card => {
    const text = card.dataset.search;
    const themeOk = state.theme === 'all' || card.dataset.theme === state.theme;
    const catOk = state.category === 'all' || card.dataset.categories.split('|').includes(state.category);
    const qOk = !state.q || text.includes(state.q);
    const show = themeOk && catOk && qOk;
    card.classList.toggle('hidden', !show);
    if(show) visible += 1;
  });
  count.textContent = String(visible);
}
document.getElementById('searchBox').addEventListener('input', applyFilters);
document.getElementById('categoryFilter').addEventListener('change', applyFilters);
document.getElementById('sortFilter').addEventListener('change', () => {
  state.sort = document.getElementById('sortFilter').value;
  const list = document.getElementById('paperList');
  const sorted = cards.slice().sort((a,b) => {
    if(state.sort === 'relevance') return Number(b.dataset.score) - Number(a.dataset.score);
    if(state.sort === 'title') return a.dataset.title.localeCompare(b.dataset.title);
    return b.dataset.published.localeCompare(a.dataset.published);
  });
  sorted.forEach(card => list.appendChild(card));
  applyFilters();
});
document.querySelectorAll('[data-theme-button]').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('[data-theme-button]').forEach(x => x.classList.remove('active'));
    btn.classList.add('active');
    state.theme = btn.dataset.themeButton;
    applyFilters();
  });
});
applyFilters();
"""


def clean(text: str | None) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def short_id(entry: ET.Element) -> str:
    raw = clean(entry.findtext("atom:id", namespaces=NS))
    return raw.rsplit("/", 1)[-1]


def link_for(entry: ET.Element, rel: str) -> str:
    for link in entry.findall("atom:link", NS):
        if link.attrib.get("rel") == rel:
            return link.attrib.get("href", "")
    return ""


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", clean(text)) if len(s.strip()) > 20]


def has_any(text: str, terms: list[str]) -> bool:
    return any(term in text for term in terms)


THEMES: list[tuple[str, str, list[str]]] = [
    (
        "QEC / fault tolerance",
        "qec",
        [
            "quantum error correction",
            "fault-tolerant",
            "fault tolerant",
            "surface code",
            "logical qubit",
            "logical gate",
            "syndrome",
            "decoder",
            "erasure",
            "ldpc",
            "gkp",
            "bosonic code",
            "magic state",
            "transversal",
        ],
    ),
    (
        "Algorithms / complexity",
        "algorithms",
        [
            "quantum algorithm",
            "quantum algorithms",
            "speedup",
            "advantage",
            "query complexity",
            "hamiltonian simulation",
            "phase estimation",
            "amplitude estimation",
            "quantum walk",
            "annealing",
            "optimization algorithm",
            "complexity",
            "qft",
            "grover",
            "shor",
        ],
    ),
    (
        "Circuits / compilation / gates",
        "circuits",
        [
            "quantum circuit",
            "quantum circuits",
            "quantum gate",
            "quantum gates",
            "compilation",
            "compiler",
            "transpilation",
            "synthesis",
            "routing",
            "t-count",
            "clifford",
            "control pulse",
            "circuit cutting",
        ],
    ),
    (
        "Hardware / processors / noise",
        "hardware",
        [
            "quantum processor",
            "quantum processors",
            "hardware",
            "superconducting",
            "trapped ion",
            "ion trap",
            "neutral atom",
            "rydberg",
            "photonic",
            "noise",
            "calibration",
            "benchmarking",
            "device",
            "ibm",
            "qubit",
        ],
    ),
    (
        "QML / data",
        "qml",
        [
            "quantum machine learning",
            "qml",
            "kernel",
            "feature map",
            "classification",
            "learning",
            "generative",
            "neural network",
            "data",
        ],
    ),
    (
        "VQA / NISQ",
        "vqa",
        [
            "qaoa",
            "vqe",
            "nisq",
            "variational quantum",
            "ansatz",
            "near-term",
            "hybrid quantum",
        ],
    ),
    (
        "Models / foundations of computation",
        "models",
        [
            "quantum computation",
            "quantum computing",
            "quantum computer",
            "quantum computers",
            "measurement-based",
            "adiabatic quantum",
            "universal quantum",
            "computational model",
        ],
    ),
]

CONTRIBUTION_RULES = [
    ("New algorithm / complexity result", ["algorithm", "complexity", "speedup", "advantage", "query", "optimization"]),
    ("New QEC or FT theory", ["error correction", "fault-tolerant", "fault tolerant", "code", "decoder", "syndrome", "logical"]),
    ("Circuit or compilation method", ["circuit", "gate", "compilation", "compiler", "synthesis", "routing", "transpilation"]),
    ("Hardware or noise benchmark", ["processor", "hardware", "noise", "calibration", "benchmark", "device", "qubit"]),
    ("QML method / application", ["machine learning", "kernel", "feature map", "classification", "learning"]),
    ("VQA / NISQ workflow", ["qaoa", "vqe", "nisq", "variational", "near-term"]),
    ("Survey / review", ["survey", "review", "perspective", "tutorial"]),
]

EVIDENCE_RULES = [
    ("Theory/proof", ["prove", "proof", "bound", "theorem", "complexity", "guarantee"]),
    ("Simulation", ["simulate", "simulation", "numerical", "statevector", "tensor network"]),
    ("Hardware experiment", ["experiment", "hardware", "processor", "device", "ibm", "quantum computer", "qubits"]),
    ("Benchmark", ["benchmark", "compare", "outperform", "baseline", "dataset", "performance"]),
    ("Software/tool", ["library", "software", "code", "package", "implementation", "framework"]),
]


def classify_theme(title: str, summary: str) -> tuple[str, str, list[str]]:
    text = f"{title} {summary}".lower()
    title_low = title.lower()
    scored: list[tuple[int, str, str]] = []
    tags: list[str] = []
    for label, slug, terms in THEMES:
        score = 0
        for term in terms:
            if term in title_low:
                score += 4
            elif term in text:
                score += 1
        if score:
            scored.append((score, label, slug))
            tags.append(label)
    if not scored:
        return "Models / foundations of computation", "models", ["Models / foundations of computation"]
    scored.sort(reverse=True)
    return scored[0][1], scored[0][2], tags[:5]


def contribution_type(title: str, summary: str) -> str:
    text = f"{title} {summary}".lower()
    for label, terms in CONTRIBUTION_RULES:
        if has_any(text, terms):
            return label
    return "Computing-related quantum method"


def evidence_type(summary: str) -> str:
    text = summary.lower()
    hits = [label for label, terms in EVIDENCE_RULES if has_any(text, terms)]
    return " + ".join(hits[:2]) if hits else "Abstract-level claim"


def claim_sentence(summary: str) -> str:
    sents = split_sentences(summary)
    priority = [
        "we introduce",
        "we propose",
        "we present",
        "we develop",
        "we show",
        "we demonstrate",
        "we prove",
        "we analyze",
        "we study",
        "our results",
        "this work",
    ]
    for sentence in sents:
        low = sentence.lower()
        if any(marker in low for marker in priority):
            return sentence
    return sents[0] if sents else "No abstract sentence was available from the arXiv API."


def assessment(theme: str, contribution: str, evidence: str, summary: str) -> str:
    text = summary.lower()
    if "survey" in text or "review" in text:
        return "Use as map/context; not a primary benchmark result."
    if "Hardware experiment" in evidence:
        return "High practical relevance; check device size, noise model, and reproducibility details."
    if theme == "QEC / fault tolerance":
        return "Central for scalable computing; check thresholds, decoder assumptions, and overhead accounting."
    if theme == "Algorithms / complexity":
        return "Algorithmic relevance; check oracle/model assumptions and classical baselines."
    if theme == "QML / data":
        return "Potentially application-facing; check dataset leakage, classical controls, and statistical testing."
    if theme == "VQA / NISQ":
        return "Near-term relevance; check barren plateaus, optimizer sensitivity, and hardware noise."
    if "Theory/proof" in evidence:
        return "Theoretical contribution; practical value depends on constants and implementation path."
    if contribution == "Circuit or compilation method":
        return "Engineering-relevant; check qubit topology, cost metric, and compilation target."
    return "Computing-relevant abstract; inspect full paper before treating the claim as established."


def relevance_score(title: str, summary: str, theme: str, contribution: str) -> int:
    title_low = title.lower()
    summary_low = summary.lower()
    score = 40
    core_title_terms = [
        "quantum computing",
        "quantum computation",
        "quantum computer",
        "quantum algorithm",
        "quantum circuit",
        "quantum gate",
        "quantum error correction",
        "fault-tolerant quantum",
        "fault tolerant quantum",
        "quantum processor",
        "quantum machine learning",
        "qaoa",
        "vqe",
        "nisq",
    ]
    score += 8 * sum(1 for term in core_title_terms if term in title_low)
    score += 2 * sum(1 for term in core_title_terms if term in summary_low)
    if theme in {"QEC / fault tolerance", "Algorithms / complexity", "Circuits / compilation / gates"}:
        score += 12
    if theme in {"Hardware / processors / noise", "VQA / NISQ", "QML / data"}:
        score += 8
    if contribution != "Computing-related quantum method":
        score += 8
    if "survey" in summary_low or "review" in summary_low:
        score += 3
    return max(0, min(100, score))


def parse_entries() -> tuple[int, list[dict[str, object]]]:
    root = ET.parse(SOURCE_XML).getroot()
    total_text = root.findtext("opensearch:totalResults", namespaces=NS)
    total = int(total_text or 0)
    entries: list[dict[str, object]] = []
    for entry in root.findall("atom:entry", NS):
        pid = short_id(entry)
        title = clean(entry.findtext("atom:title", namespaces=NS))
        summary = clean(entry.findtext("atom:summary", namespaces=NS))
        published = clean(entry.findtext("atom:published", namespaces=NS))
        updated = clean(entry.findtext("atom:updated", namespaces=NS))
        authors = [clean(a.findtext("atom:name", namespaces=NS)) for a in entry.findall("atom:author", NS)]
        categories = [c.attrib.get("term", "") for c in entry.findall("atom:category", NS)]
        primary_el = entry.find("arxiv:primary_category", NS)
        primary = primary_el.attrib.get("term", "") if primary_el is not None else (categories[0] if categories else "")
        theme, slug, tags = classify_theme(title, summary)
        contribution = contribution_type(title, summary)
        evidence = evidence_type(summary)
        entries.append(
            {
                "pid": pid,
                "title": title,
                "summary": summary,
                "published": published,
                "updated": updated,
                "authors": authors,
                "categories": categories,
                "primary": primary,
                "theme": theme,
                "slug": slug,
                "tags": tags,
                "claim": claim_sentence(summary),
                "contribution": contribution,
                "evidence": evidence,
                "assessment": assessment(theme, contribution, evidence, summary),
                "score": relevance_score(title, summary, theme, contribution),
                "abs_url": f"https://arxiv.org/abs/{pid}",
                "pdf_url": link_for(entry, "related") or f"https://arxiv.org/pdf/{pid}",
            }
        )
    return total, entries


def format_date(iso: str) -> str:
    if not iso:
        return ""
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).strftime("%d %b %Y")


def month_key(iso: str) -> str:
    if not iso:
        return "unknown"
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).strftime("%Y-%m")


def pct(count: int, total: int) -> str:
    return f"{(100 * count / total):.1f}%" if total else "0.0%"


def esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def wrap(text: str, width: int = 110) -> str:
    return "\n".join(textwrap.wrap(clean(text), width=width))


def render_theme_buttons(theme_counts: Counter[str]) -> str:
    parts = [f'<button class="active" data-theme-button="all">All <span class="count">{sum(theme_counts.values())}</span></button>']
    for label, slug, _terms in THEMES:
        count = theme_counts.get(slug, 0)
        if count:
            parts.append(
                f'<button data-theme-button="{esc(slug)}">{esc(label)} <span class="count">{count}</span></button>'
            )
    return "\n".join(parts)


def render_stats(entries: list[dict[str, object]], total_results: int) -> str:
    theme_counts = Counter(str(e["slug"]) for e in entries)
    primary_counts = Counter(str(e["primary"]) for e in entries)
    month_counts = Counter(month_key(str(e["published"])) for e in entries)
    contribution_counts = Counter(str(e["contribution"]) for e in entries)

    metric_html = f"""
      <div class="metric blue"><strong>{len(entries)}</strong><span>downloaded metadata rows</span></div>
      <div class="metric"><strong>{total_results}</strong><span>arXiv totalResults for this query</span></div>
      <div class="metric green"><strong>{len(primary_counts)}</strong><span>primary categories</span></div>
      <div class="metric orange"><strong>{len(theme_counts)}</strong><span>computed topic clusters</span></div>
    """
    month_rows = "\n".join(
        f"<tr><td>{esc(month)}</td><td>{count}</td><td><div class='bar'><span style='width:{pct(count, len(entries))}'></span></div></td></tr>"
        for month, count in sorted(month_counts.items(), reverse=True)
    )
    primary_rows = "\n".join(
        f"<tr><td>{esc(cat)}</td><td>{count}</td><td>{pct(count, len(entries))}</td></tr>"
        for cat, count in primary_counts.most_common(12)
    )
    contribution_rows = "\n".join(
        f"<tr><td>{esc(label)}</td><td>{count}</td><td>{pct(count, len(entries))}</td></tr>"
        for label, count in contribution_counts.most_common()
    )
    theme_cards = []
    label_by_slug = {slug: label for label, slug, _ in THEMES}
    for slug, count in theme_counts.most_common():
        theme_cards.append(
            f"<div class='metric'><strong>{count}</strong><span>{esc(label_by_slug.get(slug, slug))}</span></div>"
        )
    return f"""
      <div class="grid">{metric_html}</div>
      <h3>Theme counts</h3>
      <div class="grid">{''.join(theme_cards)}</div>
      <div class="grid two" style="margin-top:12px">
        <div class="card"><h3>Monthly volume</h3><table><tbody>{month_rows}</tbody></table></div>
        <div class="card"><h3>Top primary arXiv categories</h3><table><tbody>{primary_rows}</tbody></table></div>
      </div>
      <div class="card" style="margin-top:12px"><h3>Contribution type split</h3><table><tbody>{contribution_rows}</tbody></table></div>
    """


def render_options(values: list[str]) -> str:
    return "\n".join(f'<option value="{esc(v)}">{esc(v)}</option>' for v in values)


def render_paper(entry: dict[str, object]) -> str:
    authors = entry["authors"]
    author_text = ", ".join(authors[:4]) + (" et al." if len(authors) > 4 else "")
    categories = "|".join(str(c) for c in entry["categories"])
    tags = "".join(f'<span class="tag">{esc(tag)}</span>' for tag in entry["tags"])
    search_blob = " ".join(
        [
            str(entry["pid"]),
            str(entry["title"]),
            str(entry["summary"]),
            str(entry["primary"]),
            str(entry["theme"]),
            str(entry["contribution"]),
            author_text,
        ]
    ).lower()
    return f"""
      <article class="paper-card"
        data-theme="{esc(entry['slug'])}"
        data-score="{esc(entry['score'])}"
        data-title="{esc(str(entry['title']).lower())}"
        data-published="{esc(entry['published'])}"
        data-categories="{esc(categories)}"
        data-search="{esc(search_blob)}">
        <div>
          <div class="date">{esc(format_date(str(entry['published'])))}</div>
          <div class="pid"><a href="{esc(entry['abs_url'])}">{esc(entry['pid'])}</a></div>
          <div><a href="{esc(entry['pdf_url'])}">PDF</a></div>
          <span class="tag">score {esc(entry['score'])}</span>
        </div>
        <div>
          <h3 class="paper-title">{esc(entry['title'])}</h3>
          <div class="rowmeta">{esc(author_text)} · primary {esc(entry['primary'])} · {esc(entry['theme'])}</div>
          <div>{tags}<span class="tag">{esc(entry['contribution'])}</span><span class="tag">{esc(entry['evidence'])}</span></div>
          <p class="claim"><strong>Claim.</strong> {esc(entry['claim'])}</p>
          <div class="signals">
            <div><strong>Assessment</strong>{esc(entry['assessment'])}</div>
            <div><strong>Abstract signal</strong>{esc(wrap(str(entry['summary']), 280)[:620])}</div>
          </div>
        </div>
      </article>
    """


def render_html(total_results: int, entries: list[dict[str, object]]) -> str:
    theme_counts = Counter(str(e["slug"]) for e in entries)
    categories = sorted({str(c) for e in entries for c in e["categories"] if c})
    cards = "\n".join(render_paper(e) for e in entries)
    stats = render_stats(entries, total_results)
    theme_buttons = render_theme_buttons(theme_counts)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Quantum Computing arXiv Index 2026</title>
  <style>{STYLE}</style>
</head>
<body>
  <div class="shell">
    <aside class="side">
      <h2>Topic Filter</h2>
      {theme_buttons}
      <h2 style="margin-top:18px">Notes</h2>
      <p class="muted">This is a title-level, computation-focused arXiv index. It uses official arXiv metadata, not full-paper PDF extraction.</p>
      <p class="muted">Generated {esc(now)} local time.</p>
    </aside>
    <main>
      <div class="panel">
        <header>
          <div class="eyebrow">arXiv Deep Research Index</div>
          <h1>2026 Quantum Computing Papers</h1>
          <p class="muted">A narrowed, computation-focused index for papers submitted from 1 Jan 2026 through 12 Jun 2026. The scope is intentionally stricter than a broad "quantum" search: the title must explicitly signal quantum computing, computation, algorithms, circuits, gates, error correction, fault tolerance, processors, QML, QAOA, VQE, or NISQ.</p>
          <div class="card blue"><p><strong>Coverage rule.</strong> {esc(QUERY_DESCRIPTION)}</p></div>
        </header>
        <section id="synthesis">
          <h2>Trend Synthesis</h2>
          <div class="grid two">
            <div class="card green"><h3>What the corpus is selling</h3><p>Most entries frame progress around making quantum computation usable: lower-overhead error correction, better decoders, algorithmic bounds, circuit synthesis, compilation, hardware-aware benchmarking, and near-term variational or QML workflows.</p></div>
            <div class="card orange"><h3>What remains fragile</h3><p>Abstract-level claims often omit constants, hardware calibration detail, optimizer sensitivity, and fair classical baselines. Treat speedup, utility, and advantage claims as hypotheses until the full paper exposes model assumptions and reproducibility details.</p></div>
            <div class="card"><h3>How to read the rows</h3><p>The row-level "claim" is extracted from the abstract. The assessment tags are heuristic triage, designed to help decide which papers deserve full-text reading, not to replace a full review.</p></div>
            <div class="card violet"><h3>Why this is narrower</h3><p>The earlier broad query matched papers that merely mentioned quantum processors, circuits, or advantage in the abstract. This version requires a computing signal in the title, which improves precision at the cost of missing some relevant papers with indirect titles.</p></div>
          </div>
        </section>
        <section id="stats">
          <h2>Corpus Statistics</h2>
          {stats}
        </section>
      </div>
      <div class="panel">
        <section id="controls">
          <h2>All Papers</h2>
          <p class="muted"><span id="visibleCount">{len(entries)}</span> visible of {len(entries)} metadata rows.</p>
          <div class="controls">
            <input id="searchBox" placeholder="Search title, abstract, author, arXiv ID, topic">
            <select id="categoryFilter"><option value="all">All categories</option>{render_options(categories)}</select>
            <select id="sortFilter"><option value="date">Newest first</option><option value="relevance">Relevance score</option><option value="title">Title A-Z</option></select>
          </div>
        </section>
        <section id="paperList" class="paper-list">
          {cards}
        </section>
      </div>
    </main>
  </div>
  <script>{SCRIPT}</script>
</body>
</html>
"""


def main() -> None:
    if not SOURCE_XML.exists():
        raise FileNotFoundError(f"Missing source XML: {SOURCE_XML}")
    total_results, entries = parse_entries()
    entries.sort(key=lambda item: str(item["published"]), reverse=True)
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(render_html(total_results, entries), encoding="utf-8")
    print(f"wrote {OUT_HTML}")
    print(f"entries={len(entries)} totalResults={total_results}")


if __name__ == "__main__":
    main()
