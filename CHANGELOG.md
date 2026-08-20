# Changelog

All notable changes to the `.genome` specification.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.0] — 2026-08-14 (draft)

### Fixed

- Added the `hemizygous` zygosity value already emitted for haploid X, Y, and mitochondrial calls to the schema contract.

### Added

- Optional `clinical_findings.parquet`, `clinical_evidence.parquet`, `interpretations.parquet`, `gwas_associations.parquet`, `callability.parquet`, and `callable_regions.parquet` tables.
- Evidence classes separating observed data, pipeline-derived values, external annotations, reviewed interpretations, and bundle metadata.
- Machine-readable `field_glossary.json`, `inventory.json`, `raw_artifacts.json`, `transformations.json`, `omissions.json`, and `relationships.json` documents.
- Explicit callability and missing-row semantics: no matching annotation is not a negative genetic test.
- Optional Agent Exploration Profile with a bundled operating guide, read-only query CLI, query catalogue, synonyms, and expected-answer evaluations.

### Compatibility

- All additions are optional in the core v1.1 format; existing v1.0 fields retain their meaning.
- The Agent Exploration Profile makes the self-description and operational assets required only for bundles that declare that profile.

## [1.0.0] — 2026-04-XX

First public release.

### Changed from 0.9 internal draft

Significant defects identified during external technical review were corrected before public release. The following were not present in v1.0 as originally drafted:

- **Canonicalised variant ID.** Variant IDs are now formally specified as `{chrom}:{pos}:{ref}:{alt}` after `bcftools norm --atomize`. The exact normalisation command is recorded in the manifest.
- **Split confidence into orthogonal fields.** What was a single `confidence_tier` field is now three: `quality.call_confidence`, `quality.origin`, `quality.imputation_r2`. Imputed variants are no longer treated as automatically low-quality.
- **Pharmacogenomics moved to gene level.** Star alleles and phenotypes are no longer encoded at the variant level. They live in `pharmacogenomics.parquet` with one row per (gene, diplotype). Variant rows carry only `is_pgx` and `contributes_to_gene`.
- **Effect-allele binding made mandatory.** `trait_associations` rows containing `effect_size` MUST also contain `effect_type` and `effect_allele`. The bundle generator rejects input that violates this.
- **ClinVar conflict handling.** `clinvar_has_conflicts`, `clinvar_review_stars`, `clinvar_conflict_summary`, and `clinvar_submitters_count` are now distinct fields. Significance is no longer entangled with conflict status.
- **Manifest at bundle root.** Critical metadata (rule definitions, source versions, file hashes) is now in `manifest.json` at the bundle root, not only in Parquet KV metadata. Parquet KV is preserved as redundancy.
- **Consensus rules are explicit.** Every pre-computed boolean (`is_rare`, `is_actionable`, `consensus_damaging`, `clinical_grade`) declares its rule in `manifest.json.consensus_definitions`, including thresholds and source-list hashes.
- **Clinical-grade flag added.** A row-level boolean separates findings backed by guideline bodies from exploratory PRS- and GWAS-derived signals.
- **Bloom filters and gene index added.** Bloom filters on `gene.symbol`, `rsid`, and `clinvar_id` accelerate common lookups. `gene_index.parquet` enables efficient gene-scoped query planning.

### Added

- `SPEC.md` — the binding specification
- `schema.json` — JSON Schema contract
- `RATIONALE.md` — design decisions and review history
- Reference reader (Python)
- `genome-convert` CLI for VCF → bundle conversion
- Synthetic example bundle (`examples/synthetic.genome/`)
- Benchmark suite

### Out of scope for 1.0

The following are deferred to future versions:

- Structural variant representation (1.1)
- Multi-sample bundles (1.1 or 1.2)
- PRS versioning across multiple training sources for the same trait (1.1)
- Phasing serialisation across `genotype.gt` (1.1)
- Primary-findings rule for rare-disease diagnostic context (1.1)
- GRCh37/hg19 support (not currently planned)

---

## Versioning policy

- **Patch** (1.0.x) — clarifications, typo fixes, additional examples. No schema changes.
- **Minor** (1.x.0) — additive changes only (new optional columns, new optional files). v1.0 readers MUST forward-compatibly accept v1.x bundles for x > 0.
- **Major** (x.0.0) — breaking changes. Readers MUST check `schema_version` and explicitly reject unsupported major versions.

Deprecation: a field MAY be deprecated in a minor release. It MUST NOT be removed before the next major release. Removal requires 12 months of advance notice in the changelog.

---

## Reporting issues

File issues at https://github.com/genome-computer/genome-spec/issues with the `spec` label for specification questions, `schema` for schema-level concerns, `rule` for proposed changes to consensus rule definitions, and `breaking` for changes that would require a major version bump.
