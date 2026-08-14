# `scripts/`

These scripts are **reference implementations**, not the production pipeline that ships customer bundles.

If your goal is to **read** a `.genome` bundle, you don't need anything in this directory — use [`reference/reader.py`](../reference/reader.py) and the dependencies in [`reference/requirements.txt`](../reference/requirements.txt).

## `genome-convert`

A reference VCF → `.genome/1.1` converter. It demonstrates the conversion pattern described in [`SPEC.md`](../SPEC.md) §6–§9 with the default consensus rules from [`RATIONALE.md`](../RATIONALE.md): bcftools normalisation, VEP CSQ parsing, pre-computed `is_rare` / `is_actionable` / `consensus_damaging` / `clinical_grade` booleans against a manifest-declared rule, hive-partitioned Parquet output, and gene-level PGx via PharmCAT. The v1.1 evidence, callability, interpretation, and Agent Exploration Profile files are optional extensions and are not emitted by this minimal converter.

It runs on Python 3.12 with `cyvcf2`, `bcftools` ≥1.19, `pyarrow` ≥15, `jsonschema`, `click`, and (for PGx) the PharmCAT CLI vendored alongside.

The reference converter produces conformant bundles for typical inputs. Production deployments — including the one shipping bundles for genome.computer customers — extend it with their own gene lists, consensus rule overrides, observability, container packaging, and PGx caller integration. None of those are required by the spec; all are consequences of running the converter at scale.

If you want a converter for your own pipeline, fork this script as a starting point.

## `build_synthetic_bundle.py`

Generates the synthetic example bundle in [`examples/synthetic.genome/`](../examples/synthetic.genome/). Checked in for reproducibility — anyone can regenerate the example from scratch and verify it byte-matches what's in the repo.

Not part of the spec. Not used at runtime by anything else in this repository.
