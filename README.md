# `.genome` — A genome file, designed for AI

[![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)
[![Spec version](https://img.shields.io/badge/spec-1.1.0-blue.svg)](SPEC.md)

`.genome` is an open specification for a consumer genome file structured to be read correctly by general-purpose software agents — including large language models — without external knowledge or specialised tooling.

It is the file format described in the research post [*Introducing .genome, the genome file designed for AI*](https://genome.computer/research/introducing-dot-genome). This repository contains the binding specification, the reference implementation, a synthetic example bundle, and a benchmark suite.

## What's here

| File | Purpose |
|---|---|
| [`SPEC.md`](SPEC.md) | The binding specification. Read this first. |
| [`schema.json`](schema.json) | The formal JSON Schema contract for `.genome/1.1`. |
| [`profiles/agent-exploration.json`](profiles/agent-exploration.json) | Machine-readable requirements for self-explaining bundles used directly by software agents. |
| [`MIGRATION.md`](MIGRATION.md) | Safe v1.0 → v1.1 migration and backfill rules. |
| [`RATIONALE.md`](RATIONALE.md) | Design decisions, tradeoffs, and review history. |
| [`CHANGELOG.md`](CHANGELOG.md) | Versioned changes. |
| [`reference/`](reference/) | Reference reader and validator (Python). Run this against any bundle to verify conformance. |
| [`examples/synthetic.genome/`](examples/synthetic.genome/) | A complete, valid synthetic bundle. No real human data. |
| [`benchmarks/`](benchmarks/) | Reproducible benchmarks against VCF.gz baselines. |
| [`questions/`](questions/) | Canonical question set for the planned correctness evaluation. |
| [`scripts/`](scripts/) | Reference VCF→bundle converter and the synthetic-bundle generator. See [`scripts/README.md`](scripts/README.md) — these are reference implementations, not the production pipeline. |
| [`tests/`](tests/) | Smoke tests that validate the reference reader against the synthetic bundle. |

## Quick start

### Read an existing bundle

```bash
pip install -r reference/requirements.txt
python reference/reader.py examples/synthetic.genome/
```

### Query a bundle from SQL

```bash
duckdb -c "SELECT variant_id, gene.symbol, pathogenicity.clinvar_significance \
           FROM read_parquet('examples/synthetic.genome/variants.parquet/**/*.parquet', \
                              hive_partitioning=true) \
           WHERE pathogenicity.is_actionable = true \
             AND clinical_grade = true;"
```

### Convert a VCF to a bundle

The repository ships a reference converter at [`scripts/genome-convert`](scripts/genome-convert) that demonstrates the conversion pattern. It is a reference implementation, not the production pipeline that ships customer bundles. See [`scripts/README.md`](scripts/README.md) for details and dependencies before running it on real input.

## Why this exists

VCF was standardised in 2011 for sequencing pipelines. It defers semantics to external tools — pipe-delimited annotation strings, header-bound field orders, ClinVar significance encoded in punctuation, effect sizes without effect alleles, ACMG actionability defined in PDFs.

For a bioinformatician with a toolkit, this is fine. For a language model reading the file directly, it is the source of an enumerable class of hallucination. The bundle's design — typed columns, manifest-declared rules, gene-level haplotype representation, mandatory effect-allele binding — is the structural fix.

The full argument is in [`SPEC.md`](SPEC.md) §3 and in the research post.

## What this is not

- **Not a replacement for VCF.** The originating VCF ships alongside the bundle as the sovereignty layer.
- **Not a clinical diagnostic format.** The bundle records what is in the genome and the rules used to interpret it; it makes no medical recommendations.
- **Not a finished standard.** v1.1 is the current public release of an opinionated proposal. Adoption, critique, and extension are what determine whether this becomes a standard.

## What v1.1 adds

The additive v1.1 release defines structured clinical evidence and interpretations, locus and interval callability, machine-readable inventory/provenance/omission/relationship records, and explicit rules preventing missing annotations from being reported as negative genetic tests. It also defines an optional Agent Exploration Profile for bundles that ship their own bounded read-only query interface, query catalogue, synonyms, and evaluation suite.

Existing v1.0 fields are unchanged. A v1.0 reader remains forward-compatible by ignoring the new optional files and tables.

## Open questions

See [`SPEC.md`](SPEC.md) §13 for the full list. Headline gaps:

- Structural-variant representation beyond the existing discriminator
- Multi-sample bundles — deferred to v1.2
- Polygenic-score versioning across multiple training sources for one trait
- Phasing serialisation
- Primary-findings rule for rare-disease diagnostic context

We welcome input on all of these.

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md). All meaningful design decisions are made in public issues with written rationale. We are particularly interested in:

- Implementations of readers in other languages
- Adopters who want to ship `.genome` bundles alongside their existing VCF deliverables
- Reviewers who think specific design decisions are wrong and can explain why
- Researchers who can identify invariant violations we missed

## Governance

For year one, genome.computer stewards the specification. Decisions are made in public GitHub issues with written rationale and visible disagreements. If adoption warrants a neutral home — a GA4GH working group, a dedicated consortium, an RFC process — we are open to that conversation.

## License

Apache 2.0 for everything in this repository.

## Citing

If you use `.genome` in research or production:

> Ball, D. (2026). *Agent-native genomics: three structural failures of VCF and a proposal for what replaces it*. genome.computer. https://github.com/genome-computer/genome-spec

## Correspondence

research@genome.computer
