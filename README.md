# Aditya Shashank Chavan — Portfolio

Personal portfolio website showcasing data engineering expertise, projects, and a deep technical knowledge base.

**Live:** [adit0503.github.io](https://adit0503.github.io/)

## Features

- Dark/Light theme toggle with system preference detection
- Scroll-triggered animations and animated stat counters
- Filterable projects gallery (by category)
- Architecture case studies with theme-aware SVG diagrams, design decisions and trade-offs
- Skills shown as depth + production evidence, linked to case studies
- Searchable knowledge base with 60+ technical deep-dive articles
- Responsive design (mobile, tablet, desktop)
- Infinite tech stack marquee
- SEO meta descriptions on every page
- No build tools required — pure HTML/CSS/JS

## Pages

| Page | Description |
|------|-------------|
| `index.html` | Hero, about, career timeline, contact |
| `pages/experience.html` | Full work history with nested project details |
| `pages/architecture.html` | Reference lakehouse blueprint, design principles, case study index, decision records (ADRs), leadership |
| `pages/frameworks.html` | Reusable frameworks: metadata-driven ingestion, reconciliation, validation, Airflow operators, Iceberg health, AI-assisted migration |
| `pages/case-studies/*.html` | Architecture case studies (Kotak CDC lakehouse, SBI greenfield lakehouse, Definity GCP migration, Zineone real-time scoring) with SVG diagrams |
| `pages/cdc-demo.html` | Interactive CDC merge demo: late, duplicate and failed changes against two merge strategies |
| `pages/format-chooser.html` | Four questions that recommend Iceberg, Delta Lake or Hudi |
| `pages/search.html` | Passage search over case studies, experience and articles, run in the browser |
| `pages/summary.html` | One-page printable summary |
| `pages/projects.html` | Filterable project showcase with impact metrics |
| `pages/skills.html` | Depth & evidence matrix + categorized tech stack |
| `pages/education.html` | USC MS CS + Mumbai BE with coursework |
| `pages/knowledge.html` | Curated knowledge-work highlights + link to the full base |

## Knowledge Base

A searchable reference at `knowledge/index.html`, organized into categories. Each category has an index page plus individual deep-dive articles written for interview prep and real-world platform design.

| Category | Path | Articles |
|----------|------|----------|
| AI & GenAI Engineering | `knowledge/ai/` | 16 |
| Apache Spark | `knowledge/spark/` | 8 |
| Databricks on AWS | `knowledge/databricks/` | 8 |
| Orchestration (Airflow & Dagster) | `knowledge/orchestration/` | 8 |
| AWS Data Engineering | `knowledge/aws/` | 7 |
| Lakehouse & Table Formats | `knowledge/lakehouse/` | 6 |
| Platform & Infrastructure | `knowledge/platform/` | 6 |
| GCP & Databricks | `knowledge/gcp/` | 5 |

The **AI & GenAI Engineering** category covers RAG, advanced RAG, embeddings, vector search, agentic AI, grounding foundation models on unstructured data, AWS Bedrock, Claude, Databricks Mosaic AI, AI for data engineering, LLMOps, LLM fundamentals, prompt engineering, fine-tuning/PEFT, MCP, and interview prep.

## Local Development

```bash
# Open directly
xdg-open index.html

# Or start a local server
python3 -m http.server
# Visit http://localhost:8000
```

## Structure

```
├── index.html
├── sitemap.xml
├── robots.txt
├── .nojekyll
├── css/
│   ├── styles.css        # global design tokens + layout
│   ├── knowledge.css     # knowledge base styles
│   ├── cdc-demo.css      # interactive CDC demo
│   └── architecture.css  # case studies, diagrams, ADRs, frameworks
├── js/
│   ├── main.js           # theme, nav, animations, filters
│   ├── cdc-engine.js     # CDC merge simulator (no DOM)
│   ├── cdc-demo.js       # UI for the CDC demo
│   ├── case-study.js     # on-this-page section highlighting
│   └── knowledge.js      # knowledge base search
├── pages/
│   ├── architecture.html
│   ├── frameworks.html
│   ├── cdc-demo.html
│   ├── case-studies/     # kotak, sbi, definity, realtime-propensity
│   ├── education.html
│   ├── experience.html
│   ├── knowledge.html
│   ├── projects.html
│   └── skills.html
├── knowledge/
│   ├── index.html        # KB hub with search + category cards
│   ├── ai/               # AI & GenAI engineering
│   ├── spark/            # Apache Spark
│   ├── lakehouse/        # table formats & medallion
│   ├── aws/              # AWS data engineering
│   ├── gcp/              # GCP & Databricks
│   ├── databricks/       # Databricks on AWS
│   ├── orchestration/    # Airflow & Dagster
│   └── platform/         # governance, CDC, modeling, cost
├── tools/
│   ├── diagrams/         # Python SVG diagram generators
│   ├── tests/            # node --test tools/tests/*.test.js
│   ├── search/           # builds js/search-index.json
│   └── og/               # source for img/og-card.png
└── img/
    └── og-card.png       # social preview image
```

## Tech Stack

- HTML5 + CSS3 (Custom Properties, Grid, Flexbox)
- Vanilla JavaScript (IntersectionObserver, requestAnimationFrame)
- Google Fonts (Inter, JetBrains Mono)
- Hosted on GitHub Pages

## Search Index

`pages/search.html` reads `js/search-index.json`. Rebuild it after editing any page:

```bash
python3 tools/search/build_index.py
```

## Tests

```bash
node --test tools/tests/*.test.js   # also fails if the search index is out of date
```

## Architecture Diagrams

Diagrams are inline SVG generated by small Python scripts so they stay consistent and theme-aware (colours come from CSS variables in `css/architecture.css`).

```bash
cd tools/diagrams
python3 kotak.py          # regenerates the diagrams inside pages/case-studies/kotak-cdc-lakehouse.html
python3 architecture.py   # reference blueprint on pages/architecture.html
```

Each script injects its SVG between `<!--DG:name-->` and `<!--/DG:name-->` markers in the page. The social preview image `img/og-card.png` is rendered from `tools/og/og-card.html` (instructions inside the file).
