#!/usr/bin/env python3
"""
test_reader.py — End-to-end test of the .genome/1.1 reference reader against
the synthetic example bundle.

What this verifies:
  1. The synthetic example bundle exists and is conformant
  2. The reference reader validates it
  3. The reader can answer the canonical actionable_variants query
  4. The reader can answer the canonical pgx_phenotypes query
  5. Variant rows exist where expected (BRCA1, CYP2D6)
  6. The question corpus parses against its schema

Run from the repo root:
  python tests/test_reader.py

Exit code 0 on success.
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BUNDLE = REPO_ROOT / "examples" / "synthetic.genome"

sys.path.insert(0, str(REPO_ROOT / "reference"))


def _check(name, predicate, detail=""):
    if predicate:
        print(f"  ✓ {name}")
    else:
        print(f"  ✗ {name}: {detail}")
        sys.exit(1)


def main():
    print("Running .genome/1.1 reference reader tests")
    print(f"  bundle: {BUNDLE}")
    print()

    # 1-2. Reader validates bundle
    print("Test: reference reader validates the bundle")
    from reader import GenomeBundle
    bundle = GenomeBundle(BUNDLE)
    report = bundle.validate()
    _check("bundle validates", report["valid"])
    _check("schema_version is 1.1.0", bundle.manifest["schema_version"] == "1.1.0")
    _check("schema version matches manifest", bundle.schema["version"] == bundle.manifest["schema_version"])
    print()

    # 3. Actionable query
    print("Test: actionable_variants query returns results")
    actionable = bundle.actionable_variants()
    _check("actionable count > 0", len(actionable) > 0,
           f"expected >0, got {len(actionable)}")
    for row in actionable:
        _check(
            f"actionable row {row['variant_id']} has clinvar_significance",
            row["clinvar_significance"] in ("Pathogenic", "Likely_pathogenic"),
            f"got {row['clinvar_significance']}",
        )
    print()

    # 4. PGx query
    print("Test: pgx_phenotypes query returns results")
    pgx = bundle.pgx_phenotypes()
    _check("pgx count > 0", len(pgx) > 0)
    pgx_genes = {row["gene_symbol"] for row in pgx}
    _check("CYP2D6 present", "CYP2D6" in pgx_genes,
           f"genes: {pgx_genes}")
    print()

    # 5. Variants in BRCA1
    print("Test: variants_in_gene returns BRCA1 variants")
    brca1 = bundle.variants_in_gene("BRCA1")
    _check("BRCA1 variants exist", len(brca1) > 0)
    print()

    # 6. Question corpus parses
    print("Test: canonical question corpus is well-formed")
    questions_path = REPO_ROOT / "questions" / "v0" / "questions.json"
    schema_path = REPO_ROOT / "questions" / "v0" / "schema.json"
    if questions_path.exists() and schema_path.exists():
        try:
            import jsonschema
            corpus = json.loads(questions_path.read_text())
            schema = json.loads(schema_path.read_text())
            jsonschema.validate(corpus, schema)
            _check(f"question corpus has {len(corpus)} entries", len(corpus) >= 30)
        except ImportError:
            print("  ⚠ jsonschema not installed; skipping corpus validation")
    print()

    # 7. Rule provenance
    print("Test: manifest declares all required rule definitions")
    rule = bundle.rule("is_actionable")
    _check("is_actionable rule declared", rule is not None and "rule" in rule)
    _check("is_actionable has gene_list_sha256",
           "gene_list_sha256" in rule)

    rule = bundle.rule("consensus_damaging")
    _check("consensus_damaging rule declared", rule is not None and "rule" in rule)
    _check("consensus_damaging declares tools",
           "tools" in rule and len(rule["tools"]) >= 2)

    print()
    print("Test: v1.1 evidence and agent-profile contracts are present")
    defs = bundle.schema.get("$defs", {})
    for definition in (
        "ClinicalFindingRow", "ClinicalEvidenceRow", "CallabilityRow",
        "CallableRegionRow", "InterpretationRow", "GwasAssociationRow",
        "FieldGlossary", "Inventory", "RawArtifacts", "Transformations",
        "Omissions", "Relationships",
    ):
        _check(f"schema defines {definition}", definition in defs)

    profile_path = REPO_ROOT / "profiles" / "agent-exploration.json"
    profile = json.loads(profile_path.read_text())
    _check("profile requires at least 30 evaluations",
           profile["minimum_evaluation_cases"] >= 30)
    _check("profile requires callability operation",
           "callability" in profile["required_cli_operations"])
    _check("profile requires absence rule",
           "check_callability_before_absence" in profile["required_operating_rules"])

    print()
    print("All reference reader tests passed.")


if __name__ == "__main__":
    main()
