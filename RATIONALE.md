# Rationale

This document records the reasoning behind significant design decisions in `.genome/1.x`. It is intentionally argumentative — every decision below was made against credible alternatives, and the alternatives are documented so future revisions can reconsider them.

The intent is twofold: to give external implementers the context they need to evaluate whether each decision was correct, and to make the spec's evolution transparent. Anyone reading a `.genome` bundle should be able to trace any design choice back to the reasoning that produced it.

---

## Why a bundle, not a single file

**Decision:** A `.genome` bundle is a directory containing multiple files with distinct intended consumers.

**Alternatives considered:**
- Single Parquet file with everything embedded
- Tar archive that is opaque to consumers
- A new monolithic file format

**Reasoning:** A genome deliverable serves multiple readers — clinicians, agents, partners, researchers, the user themselves. Forcing them into one file conflates them. The bundle pattern (used by `.app` on macOS, by Apache Iceberg tables, by ML model checkpoints) lets each audience reach for the artifact native to their workflow without parsing an envelope they don't care about. The cost is one level of directory; the benefit is that the bundle scales with the product across audiences and over time.

A bundle MAY be packaged as a tar archive for transport (§4 of the spec).

---

## Why duplicate metadata into manifest.json

**Decision:** Every interpretive rule and every file's SHA256 hash live in `manifest.json` at the bundle root, even though Parquet supports key-value metadata.

**Alternatives considered:**
- Rely solely on Parquet KV metadata
- Embed manifest in `schema.json`

**Reasoning:** Parquet KV metadata is preserved by Arrow and DuckDB but stripped by some Spark readers, by many cloud storage CLIs, and by file-copy operations that don't preserve extended attributes. A specification that depends on metadata surviving every tool in the chain fails silently. `manifest.json` is plain text at the bundle root — it survives anything that can copy a directory.

We duplicate critical metadata into Parquet KV anyway, for redundancy. But the manifest is the source of truth.

This decision was sharpened by external review pointing out that "many tools drop KV metadata; users will move files; this is your reproducibility anchor." The original v0.9 draft had manifest content only in Parquet KV.

---

## Why pharmacogenomics at the gene level, not the variant level

**Decision:** Star alleles, phenotypes, and CPIC guidance live in `pharmacogenomics.parquet` (one row per gene/diplotype). Variant-level rows carry only `is_pgx` and `contributes_to_gene`.

**Alternatives considered:**
- Star allele as a string field on the variant row
- Phenotype as a derived column on every variant in a PGx gene

**Reasoning:** Star alleles are haplotypes — combinations of variants on the same chromosome, sometimes involving copy-number variation (CYP2D6 especially) or gene conversion (CYP2D7). They cannot be represented at the variant level without contradiction. Encoding `star_allele = "*4"` on a single SNV produces inconsistencies whenever the same row contributes to multiple diplotype calls.

The clinical pharmacogenomics community has converged on gene-level diplotype representation (PharmCAT, CPIC's own tooling). v1.0 follows the existing convention, which also happens to be the only correct one.

This decision was sharpened by external review: "Star alleles are haplotype-based, multi-variant, sometimes structural (copy number, gene duplications). Encoding star_allele + phenotype at the single-variant row level will create contradictions." The original v0.9 draft attempted to encode phenotype at the variant level.

---

## Why split confidence into orthogonal fields

**Decision:** `quality.call_confidence`, `quality.origin`, and `quality.imputation_r2` are three separate fields, never to be conflated.

**Alternatives considered:**
- Single `confidence_tier` string with values like "high", "medium", "low", "imputed"
- Boolean `is_imputed` plus a single quality score

**Reasoning:** Mixing technical call quality (DP, GQ) with statistical inference origin (observed vs imputed) with imputation accuracy (R²) into a single field was a recurring source of error in earlier drafts and in existing genomics tooling. Specifically, `imputed` is often treated as equivalent to "low quality," which is incorrect — TOPMed-imputed variants at R² > 0.95 are frequently higher confidence than marginal directly-genotyped calls.

Three orthogonal fields force the consumer to make the distinction. The reader can apply whatever interpretation is appropriate for their use case.

---

## Why `effect_allele` is mandatory when `effect_size` is present

**Decision:** A row in `trait_associations` containing `effect_size` MUST also contain `effect_type` and `effect_allele`. Bundle generators reject input that violates this.

**Alternatives considered:**
- Default `effect_allele` to `alt`
- Allow null `effect_allele` with a documented convention

**Reasoning:** A GWAS effect size without the allele it is measured against is meaningless. A "protective" variant with OR 0.72 relative to the minor allele is a "risk" variant with OR 1.39 relative to the major allele. Half the GWAS literature has been re-analysed because of exactly this kind of ambiguity. Defaulting to `alt` is wrong roughly half the time. A convention is wrong whenever a generator doesn't follow it.

The strict requirement turns a soft documentation problem into a hard schema-validation problem. A bundle that omits `effect_allele` is non-conformant; a reader cannot accidentally surface a flipped effect.

This was the most-cited single defect by external reviewers of v0.9.

---

## Why `clinical_grade` is a row-level boolean

**Decision:** Every variant row carries a `clinical_grade` boolean computed against a manifest-declared rule.

**Alternatives considered:**
- Separate tables for clinical-grade vs exploratory data
- A `data_source` column that the consumer must interpret

**Reasoning:** A user asking "what should I act on?" needs findings backed by guideline bodies. A user asking "what does my genome suggest about caffeine?" can include exploratory PRS-derived signals. Both queries should be expressible as predicates on the same table; the difference must be a column, not a structural division.

Putting `clinical_grade` at the row level forces the distinction to be made at pipeline time, against a versioned rule, rather than reconstructed by every consumer at query time. It also means an agent can default to `WHERE clinical_grade = true` for clinical questions without restructuring its queries.

---

## Why pre-compute interpretive booleans

**Decision:** `is_rare`, `is_actionable`, `consensus_damaging`, and `clinical_grade` are pre-computed at pipeline time against versioned rules in the manifest.

**Alternatives considered:**
- Leave interpretation to consumers
- Provide a "computed view" generation tool that runs at read time

**Reasoning:** This is the central design decision of the spec. The full argument is in the [research post](https://genome.computer/research/introducing-dot-genome) and in `SPEC.md` §3.

Short version: when interpretation lives at inference time, every consumer makes the same decision (often inconsistently) using whatever knowledge happens to be in their context. When interpretation lives at pipeline time, the decision is made once, deterministically, against a rule anyone can audit. This trades flexibility for determinism — the cost is that disagreements move from runtime to schema design, which is exactly where you want them.

The mitigations against schema overreach (raw underlying fields preserved, rules visible in manifest, public governance) are documented in `SPEC.md` §6 of the research post.

## Why missing annotations are not negative results

**Decision:** v1.1 makes absence semantics and callability explicit. A missing variant, finding, evidence, or PGx row means only that no matching record was retained in that table. A reader may make a site-level negative claim only from an explicit reference genotype or applicable locus-level callability evidence.

**Reasoning:** Annotation tables are lossy views shaped by source coverage, filtering, assay scope, pipeline configuration, and retention policy. Treating an empty lookup as a homozygous-reference result collapses all of those boundaries into a false negative. Callability tables preserve the analytical evidence needed to distinguish “not returned” from “confidently assessed and reference.”

## Why interpretations are separate records

**Decision:** v1.1 adds `interpretations.parquet` with explicit claim type, model matching, evidence snapshot, review status, confirmation requirement, and reviewer metadata.

**Reasoning:** A boolean such as `is_actionable` is useful for deterministic filtering but cannot represent inheritance, penetrance, analytical confidence, guideline basis, or whether a human reviewed the claim. Separating interpretation records prevents an agent from reverse-engineering clinical meaning from unrelated flags while preserving the underlying variant and evidence rows.

## Why agent operability is a profile

**Decision:** the Agent Exploration Profile requires a bundled operating guide, query CLI, catalogue, synonyms, provenance documents, and evaluations, while those files remain optional in the v1.1 core format.

**Reasoning:** these assets materially improve direct exploration in Codex, Claude Code, and future agent systems, but making them new core requirements would break v1.0 conformance under the specification's semantic-version policy. A profile lets issuers promise a maximally self-explaining bundle without forcing every scientific reader to execute or ship agent tooling.

---

## Why partition by chromosome, not by gene

**Decision:** `variants.parquet/` is hive-partitioned by `chrom`. Gene-scoped query acceleration comes from bloom filters and `gene_index.parquet`, not from partitioning.

**Alternatives considered:**
- Cluster by `gene.symbol`
- Two-level partitioning (chrom + position bucket)

**Reasoning:** Genes overlap. Intergenic variants have no gene. Regulatory variants sometimes associate with multiple genes at distance. Clustering by `gene.symbol` creates pathological edge cases for every variant that doesn't fit the model.

Chromosome is a property every variant has exactly one of. It is the natural primary partition. We accelerate gene queries through bloom filters on `gene.symbol` and a tiny `gene_index.parquet` that maps genes to chromosomal ranges — agents query the index first, then pull the range. Same performance as cluster-by-gene, none of the edge cases.

---

## Why zstd, not snappy

**Decision:** All Parquet files use zstd compression.

**Alternatives considered:**
- Snappy (the Parquet historical default)
- Uncompressed

**Reasoning:** Zstd at level 3 is roughly 25-30% smaller than snappy at comparable read speed and is now well-supported in the Arrow ecosystem. For a consumer product where bundles may sit in cloud storage or on personal devices for years, the storage cost compounds. The compression decision is invisible to the consumer (Arrow handles it transparently), so there is no usability tradeoff.

---

## Why ship the VCF alongside the bundle

**Decision:** The originating VCF is preserved as a sovereignty artifact. The bundle does not replace it.

**Alternatives considered:**
- Bundle replaces VCF entirely
- Bundle is derivable from VCF on demand, no archival

**Reasoning:** The bundle is opinionated. Every opinion is a place where a researcher, partner, or customer might disagree. The VCF is the ground truth from which the bundle was derived. Shipping both means the customer never has to trust our interpretive layer — they can always fall back to the raw signal, run their own pipeline, validate independently.

Removing the VCF would force adopters to either trust our interpretation completely or maintain duplicate pipelines. Both are worse than the small storage cost of keeping the VCF.

---

## What we got wrong in v0.9 (review history)

External technical reviewers caught several defects in the v0.9 draft. The corrections are now baked into v1.0.

**v0.9 defects identified by review and fixed in v1.0:**

1. `variant_id` was not formally canonicalised. Fixed by mandating bcftools norm + atomize and specifying the exact format.
2. `confidence_tier` conflated three orthogonal dimensions. Split into `call_confidence`, `origin`, `imputation_r2`.
3. Pharmacogenomics was attempted at the variant level. Moved to a separate gene-level table.
4. `effect_size` could appear without `effect_allele`. Made `effect_type` and `effect_allele` mandatory when `effect_size` is non-null.
5. `consensus_damaging` rule was implicit. Now formally declared in the manifest.
6. ClinVar conflicts were not separable from significance. Added `clinvar_has_conflicts`, `clinvar_review_stars`, `clinvar_conflict_summary`.
7. Critical metadata lived only in Parquet KV. Duplicated into `manifest.json` at the bundle root.
8. Clinical-grade vs exploratory signals were not distinguished. Added row-level `clinical_grade` boolean.

We are explicit about this history because the alternative — quietly fixing defects without admitting they existed — would suggest the spec arrived complete. It did not. It arrived through review, and we expect v1.1 to arrive the same way.

---

## What we are deliberately not deciding in v1.0

These are open questions. v1.0 takes no position; v1.1 will, based on input from the community.

- **Structural variants.** Inversions, translocations, large deletions, repeat expansions. Multiple competing representations exist (BND, symbolic alleles, graph-based). We have not yet committed.
- **Multi-sample bundles.** Trios, cohorts, and clinical comparison workflows. The schema anticipates this (genotype is sample-scoped) but the partition layout is open.
- **PRS versioning.** A PRS computed from 2024 summary statistics is not the same as the same-named PRS in 2026. We record training source and date but have not formalised multi-version coexistence.
- **Phasing.** `genotype.phased` is a boolean; how phase serialises across `genotype.gt` for callers that provide it is currently implementation-dependent.
- **Primary-findings context.** The `is_actionable` rule targets ACMG secondary findings. Rare-disease diagnostic contexts need a different rule. Whether this is a config option or a separate flag is undecided.

---

*Last updated: 1.1.0 draft, August 2026.*
