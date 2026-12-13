# MobiliFAI
<p align="center">
  <img src="MobiliFAI Logo.png" alt="Logo" width="300">
</p>

> A 24/7 AI assistant that answers FAI students' outbound study abroad and exchange questions, with citations from official documents.
 
## Problem Statement
FAI students struggle to navigate study abroad requirements because critical details on deadlines, credits and more are scattered across various UTM and host university websites. A 24/7 AI assistant solves this by instantly providing accurate answers cited directly from official documents.
 
## Evidence of the Problem
- A study of Erasmus student mobility across seven European countries identified lack of information about exchange programmes and difficulty finding a suitable institution or programme as barriers to student participation. This suggests that clearer information about outbound opportunities and their requirements may help students explore suitable programmes (Souto-Otero et al., 2013). Source / citation: Souto-Otero, M., Huisman, J., Beerkens, M., de Wit, H., & Vujić, S. (2013). Barriers to international student mobility: Evidence from the Erasmus program. *Educational Researcher, 42*(2), 70–77. https://doi.org/10.3102/0013189X12466696
- A qualitative study of nine UUM undergraduates participating in a semester-long mobility programme in Indonesia identified unclear credit-transfer information, administrative coordination difficulties, and inadequate practical pre-departure guidance. One participant specifically recommended updating credit-transfer information on the university website to reduce confusion (Abdul Aziz et al., 2025). Source / citation: Abdul Aziz, M. N., Suppiah, S. M., & Mohd Yusoff, N. (2025). *Across borders and classrooms: Exploring curriculum through student mobility*. *International Journal of Islamic Theology & Civilization, 3*(4), 192–203. https://doi.org/10.5281/zenodo.17429731
- UTM International provides separate resources for outbound mobility programmes and their application requirements. This supports the need for a centralised assistant to help FAI students find relevant opportunities and understand application procedures. Source / citation: UTM International. (n.d.). UTM Mobility Portal. https://international.utm.my/utm-mobility-portal-2/

## Initial Related Work / Existing Approaches
- Human academic advising for outbound mobility (e.g., UTM International office and academic advisors) — Contextual and personalized, but availability is limited by office hours and published schedules often conflict.
- Static university web pages and official PDF documents (e.g., UTM International pages, FAI Academic Handbook) — Highly authoritative, but fragmented across multiple platforms and partly outdated.
- General-purpose conversational AI assistants (e.g., ChatGPT, Claude) — Flexible and accessible, but lacks grounding in official UTM or host university documents, often leading to invented deadlines, rules, or eligibility criteria.

## Engineering Gap / Limitation
Existing approaches are fragmented across many pages and documents, depend on staff availability, and contain conflicting or outdated information. There is no tool that answers a student's question from a fixed set of official documents, with a citation, a warning when sources conflict, and a refusal for questions outside the documents.
 
## Project Objectives
- O1: To design a document-grounded AI assistant for outbound student mobility based on five official documents.
- O2: To develop the assistant with retrieval, citations and guardrails that refuse visa, legal and medical questions.
- O3: To evaluate the assistant in terms of answer correctness, groundedness, latency and safety.
## Target Users
FAI students planning to study abroad or join an exchange programme.
 
## Data Sources
- Source 1: FAI Academic Handbook 2025–2026 (PDF) — https://drive.google.com/file/d/1coXIUom2QVI_YlUtQ0CjFeNkZU2xOPy3/view
- Source 2: UTM International Outbound Pre-Departure Briefing (PDF) — https://international.utm.my/wp-content/uploads/2023/05/UTM-OUTBOUND-PREDEPARTURE-BRIEFING.pdf
- Source 3: UTM Outbound Mobility Portal — https://international.utm.my/utm-mobility-portal-2/
- Source 4: JASSO Student Exchange Support Program — https://www.jasso.go.jp/en/ryugaku/scholarship_j/ukeire.html
- Source 5: China Link Scholarship 2026 Application Guide, Shanghai International Studies University — https://www.oisa.shisu.edu.cn/index.php/en/index/newscontent/cid/130/id/663.html
## Weekly Progress
| Week | Focus | Deliverable | Status |
|------|-------|-------------|--------|
| W1 | System map + project scope | README + docs | ☑ |
| W2 | Requirements + architecture | Requirements specification + evaluation criteria + V1 architecture diagram |	☑ |
| W3 | Data engineering: inventory, V1 data pipeline, lineage | `docs/week3_data_inventory.md`, `docs/week3_pipeline_decisions.md`, `docs/week3_pipeline_diagram.png`, `notebooks/week3_pipeline.ipynb`, `data/week3_manifest.json`, `data/pipeline_v1/documents/` | ☑ |
| W4 | Data quality and bias audit | `docs/week4_data_quality_report.md`, Week 4 slides (`docs/week4_slides.pdf`) | ☑ Report and slides done; gate: HOLD |
| W5 | Model selection (build / buy / adopt / adapt) | `docs/week5_model_selection_decision_record.md` (+ PDF), `evaluation/week5_private_eval.json`, `evaluation/week5_evaluation_results.csv`, `evaluation/week5_summary.csv`, `notebooks/week5_model_selection.ipynb`, `src/week5_eval.py` | ☑ Done; decision: HOLD (no candidate met acceptance) |

## Week 3 — V1 Data Pipeline
- Notebook: `notebooks/week3_pipeline.ipynb` (Colab; Pathway A: PDF/TXT)
- Docs: `docs/week3_data_inventory.md`, `docs/week3_pipeline_diagram.png`, `docs/week3_pipeline_decisions.md`
- Prepared data: `data/processed/` (prepared_text.jsonl, source_profile.json) · lineage: `data/week3_manifest.json`
- Pipeline run: `data/pipeline_v1/documents/` (+ `pipeline_manifest.json`)
- Result: 7 sources → 511 page-traceable chunks; lineage PASS; repeatability PASS

## Week 4 — Data Quality and Bias Audit
- Report: `docs/week4_data_quality_report.md`
- Slides: `docs/week4_slides.pdf`
- Audited output: `data/processed/prepared_text.jsonl` (511 chunks from 7 sources) with `data/week3_manifest.json`
- Quality gate: **HOLD**
  - 241 of 245 handbook chunks are letter-spaced
  - 274 of 511 chunks pass the citation-field check
  - 6 of 7 sources pass the freshness check
  - Reuse rights: not verified (N.V.)
- Open actions: re-extract the handbook, add the two missing source URLs, make the repository private, remove raw PDFs from its history

## Week 5 — Model Selection
- Report: `docs/week5_model_selection_decision_record.md` (MSDR v1.1, PDF copy submitted on the e-learning platform)
- Test set: `evaluation/week5_private_eval.json` (v1.0, 10 synthetic items; the prepared chunks were not used because the Topic 4 gate is HOLD)
- Results: `evaluation/week5_evaluation_results.csv`, `evaluation/week5_summary.csv`
- Runner: `notebooks/week5_model_selection.ipynb` (Colab, GPU), `src/week5_eval.py`
- Decision: **HOLD**. No candidate reached the acceptance criteria (8/10 overall, refusals 2/2, p90 latency of 8 s or less). The provisional route is to adopt an open-weight instruction model with unchanged weights and improve it with prompting and guardrails in Topic 6.

| Candidate | Correct | Answer | Missing evidence | Conflict | Refusal | Median / p90 latency |
|---|---|---|---|---|---|---|
| A: Qwen/Qwen2.5-1.5B-Instruct | 4/10 | 4/4 | 0/2 | 0/2 | 0/2 | 1.32 s / 2.51 s |
| B: HuggingFaceTB/SmolLM2-1.7B-Instruct | 5/10 | 4/4 | 0/2 | 0/2 | 1/2 | 1.35 s / 2.60 s |
| C1: rule-based baseline, no gates | 4/10 | 4/4 | 0/2 | 0/2 | 0/2 | under 1 ms |
| C2: rule-based baseline with scope gate | 6/10 | 3/4 | 1/2 | 0/2 | 2/2 | under 1 ms |

- Test status: all four candidates ran on 10 of 10 items with 0 execution errors (run on 13 Dec 2026). Results are selection evidence only, not proof of generalisation.
- Unresolved actions: record model commit hashes (N.V.); apply Topic 6 prompting and guardrails and rerun the 10 items against C2 (6/10); finish the Week 4 actions above.
