# Migrating `.genome/1.0` bundles to `.genome/1.1`

Version 1.1 is additive. Existing v1.0 variant, PGx, gene-index, PRS, and findings records retain their meaning. Migration MUST produce a new immutable bundle generation; it MUST NOT silently rewrite a delivered interpretation snapshot in place.

## Migration classes

### Packaging-only migration

A generator MAY add the Agent Exploration Profile assets, field glossary, inventory, raw-artifact disposition, transformations, omissions, and relationships using only information already present in a v1.0 bundle and its generation records. This does not require rerunning genomic annotation.

Unknown information MUST remain unknown. For example, if site-level coverage was not retained, the migration records that limitation in `omissions.json`; it MUST NOT create a negative genotype or synthetic callability row.

### Semantic migration

Creating or refreshing clinical evidence, interpretations, pharmacogenomic calls, polygenic scores, or external annotations is re-interpretation. It requires the applicable retained inputs and source snapshots, produces new dated evidence, and MUST follow the recomputability rules in `SPEC.md` §10.3.

If the required raw or sovereignty artifact was deleted or never received, the migration MUST say so in `raw_artifacts.json`. The issuer may request a new source upload, but MUST NOT claim that a semantic refresh was completed from unavailable inputs.

## Recommended migration procedure

1. Validate the source bundle and record its SHA256 and schema version.
2. Extract into an isolated workspace; reject links, devices, and unsafe paths.
3. Preserve existing authoritative and derived data files unless the migration explicitly performs re-interpretation.
4. Generate the applicable v1.1 optional tables and Agent Exploration Profile assets.
5. Populate omissions and raw-artifact dispositions before making any absence-sensitive claim.
6. Validate joins, field-glossary coverage, read-only query behaviour, truncation metadata, and expected-answer evaluations.
7. Copy the published v1.1 `schema.json` byte-for-byte into the new bundle.
8. Write `manifest.json` last with a new generation time, pipeline version, source-bundle digest, and hashes for every retained file.
9. Publish to a new versioned object or identifier, verify it, then atomically promote the issuer's active pointer.
10. Retain the previous generation for rollback according to the issuer's retention policy.

Users who already downloaded a bundle receive no automatic file mutation. Issuers SHOULD provide a new download or a local, read-only upgrader that creates a separate v1.1 output.

## Conformance declaration

A migrated bundle declares `schema_version: "1.1.0"`. If it satisfies `SPEC.md` §12, it also declares:

```json
{
  "profiles": {
    "agent_exploration": "1.0.0"
  }
}
```

Merely copying a `readmygenome/` directory does not establish profile conformance; all required metadata, operations, operating rules, and evaluations must be present and pass validation.
