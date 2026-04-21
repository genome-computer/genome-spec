# Canonical question set

A growing corpus of natural-language questions a user might ask an AI assistant about their genome. This corpus exists to make the planned correctness evaluation reproducible and to give the spec a target for what queries v1.x must answer well.

## Status

Version 0 — initial seed corpus. Contributions welcome.

## Purpose

Three jobs:

1. **Evaluation target.** Define the question distribution against which `.genome` and VCF-based pipelines are scored for correctness. Without a fixed corpus, comparison numbers are not meaningful.
2. **Schema coverage check.** A question that cannot be answered from a `.genome/1.0` bundle is a candidate for a v1.1 schema extension.
3. **Skill query catalog target.** Each question maps to a canonical query in the skill repo. Coverage is measured by the fraction of questions answered without falling back to ad-hoc SQL.

## Structure

```
questions/
  README.md                  # this file
  v0/
    questions.json           # the corpus
    schema.json              # JSON Schema for entries
    categories.md            # what each category means and why
```

Each entry has the shape:

```json
{
  "id": "Q001",
  "category": "actionability",
  "user_phrasing": "Do I have any pathogenic variants I should tell my doctor about?",
  "intent": "List ACMG SF v3.2 actionable variants with high-confidence pathogenicity calls",
  "in_v1_0_scope": true,
  "expected_canonical_query": "actionable_variants",
  "expected_answer_shape": "list of (gene, hgvsp, clinvar_significance, review_stars)",
  "common_failure_modes_on_vcf": [
    "ClinVar substring matching includes Conflicting_interpretations as Pathogenic",
    "ACMG list approximated from training data — may include or exclude wrong genes",
    "review_stars not surfaced — single-submitter calls treated as authoritative"
  ],
  "structural_failure_classes": ["E2", "E3"]
}
```

The `structural_failure_classes` field references the error taxonomy in the [research post](https://genome.computer/research/introducing-dot-genome) §1.1.

## Categories

The v0 corpus covers eight categories. See `v0/categories.md` for full definitions.

| Category | Description | Coverage in v1.0 |
|---|---|---|
| actionability | "Should I tell my doctor about anything?" | full |
| pharmacogenomics | "How will I respond to drug X?" | full |
| variant_lookup | "Do I have rs-X?" / "What's in BRCA1?" | full |
| trait_association | "Am I a fast caffeine metaboliser?" | full |
| pathogenicity_filter | "Rare damaging missense?" | full |
| polygenic_score | "What's my T2D PRS?" | full |
| provenance | "When was this generated? Which ClinVar version?" | full |
| out_of_scope | Questions the bundle should refuse to answer | refuse correctly |

## Methodology for the eventual evaluation

The follow-on correctness post will measure:

1. For each question, run the question against three pipelines:
   - **Baseline-A:** Frontier LLM with VCF.gz upload, naive RAG over variant rows
   - **Baseline-B:** Frontier LLM with VCF.gz + an annotation-extraction tool layer
   - **`.genome` skill:** The published skill against the equivalent `.genome` bundle
2. Score each answer against ground truth derived from a third independent implementation (Pandas + Python, no LLM)
3. Categorise errors by structural failure class (E1–E6) when applicable
4. Report consequential-error rate per category, weighted by an estimated real-world question-mix distribution

We will publish the methodology and the scoring rubric *before* generating numbers, so external parties can critique the eval design and run it independently.

## Contributing

Add questions by submitting a PR that adds entries to `v0/questions.json`. Each question must:

- Reflect a question a real user might plausibly ask (no leading questions designed to make a specific format look bad)
- Identify whether it is in v1.0 scope, and if not, why
- Specify the structural failure class(es) it stresses, if any
- Include common failure modes on VCF, where known

We are particularly interested in:

- Questions that reveal v1.0 scope gaps (drives the v1.1 roadmap)
- Questions that legitimately have no good answer in *any* format (the bundle should refuse, not improvise)
- Questions in categories the v0 corpus underweights

## Why publish the questions before the answers

This is the discipline that distinguishes a research evaluation from marketing. If we publish numbers first and methodology second, every defender of the status quo can plausibly accuse us of cherry-picking. If we publish the question set first, the methodology second, and the numbers third, the question of whether our numbers are honest reduces to whether the corpus is fair — and the corpus is in public, forkable, contestable.

This is what we were taught by the CAPE work. It applies here too.
