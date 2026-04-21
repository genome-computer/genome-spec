#!/usr/bin/env python3
"""
Generate a synthetic .genome/1.0 bundle for testing the spec, the skill,
and downstream tooling. No real human data; values are sampled from
plausible distributions but not derived from any individual.

Output: examples/synthetic.genome/ directory matching the .genome/1.0 spec.
"""

import json
import hashlib
import random
import shutil
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

# ---------- determinism ----------
random.seed(42)

OUT = Path("/home/claude/genome-spec/examples/synthetic.genome")
if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True)

# ---------- realistic-ish reference data ----------

CHROMS = [f"chr{i}" for i in range(1, 23)] + ["chrX", "chrY", "chrM"]

# A small set of real gene symbols across various categories
GENES = [
    # ACMG SF v3.2 (subset)
    ("BRCA1", "chr17", 43044295, 43125483, "ACMG"),
    ("BRCA2", "chr13", 32315086, 32400266, "ACMG"),
    ("MLH1", "chr3", 36993329, 37050918, "ACMG"),
    ("MSH2", "chr2", 47403067, 47634501, "ACMG"),
    ("APC", "chr5", 112707518, 112846239, "ACMG"),
    ("LDLR", "chr19", 11089462, 11133829, "ACMG"),
    ("KCNQ1", "chr11", 2444674, 2849109, "ACMG"),
    ("RYR2", "chr1", 237205723, 237997287, "ACMG"),
    # CPIC PGx (subset)
    ("CYP2D6", "chr22", 42126499, 42130881, "PGx"),
    ("CYP2C19", "chr10", 94762681, 94855547, "PGx"),
    ("CYP2C9", "chr10", 94938657, 94989390, "PGx"),
    ("VKORC1", "chr16", 31090838, 31094711, "PGx"),
    ("TPMT", "chr6", 18128310, 18155374, "PGx"),
    ("DPYD", "chr1", 97543299, 98388615, "PGx"),
    ("SLCO1B1", "chr12", 21176835, 21285975, "PGx"),
    # Other common gene-of-interest
    ("CFTR", "chr7", 117480025, 117668665, "other"),
    ("HFE", "chr6", 26087281, 26098571, "other"),
    ("MTHFR", "chr1", 11785723, 11806103, "other"),
    ("APOE", "chr19", 44905796, 44909393, "other"),
    ("ACE", "chr17", 63477061, 63498380, "other"),
    ("ACTN3", "chr11", 66546413, 66563334, "other"),
    ("FTO", "chr16", 53703963, 54121941, "other"),
    ("COMT", "chr22", 19929262, 19957498, "other"),
]

ACMG_GENES = {g[0] for g in GENES if g[4] == "ACMG"}
PGX_GENES = {g[0] for g in GENES if g[4] == "PGx"}

CONSEQUENCES = [
    ("missense_variant", "MODERATE", 0.50),
    ("synonymous_variant", "LOW", 0.20),
    ("intron_variant", "MODIFIER", 0.15),
    ("3_prime_UTR_variant", "MODIFIER", 0.05),
    ("5_prime_UTR_variant", "MODIFIER", 0.03),
    ("stop_gained", "HIGH", 0.02),
    ("splice_donor_variant", "HIGH", 0.02),
    ("frameshift_variant", "HIGH", 0.02),
    ("inframe_deletion", "MODERATE", 0.01),
]

CLINVAR_VALUES = [
    ("Pathogenic", 0.02),
    ("Likely_pathogenic", 0.03),
    ("Uncertain_significance", 0.10),
    ("Conflicting_interpretations", 0.05),
    ("Likely_benign", 0.10),
    ("Benign", 0.20),
    (None, 0.50),  # unannotated
]


def weighted_choice(pairs):
    items, weights = zip(*pairs)
    return random.choices(items, weights=weights, k=1)[0]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def sha256_dir(path: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(path.rglob("*")):
        if p.is_file():
            h.update(p.relative_to(path).as_posix().encode())
            h.update(b"\0")
            with p.open("rb") as f:
                while chunk := f.read(1024 * 1024):
                    h.update(chunk)
    return h.hexdigest()


# ---------- generate variant rows ----------

def random_allele():
    return random.choice(["A", "C", "G", "T"])


def make_variant_row(chrom, pos, gene_symbol, gene_chrom, in_gene_range):
    ref = random_allele()
    alt = random.choice([a for a in "ACGT" if a != ref])
    variant_id = f"{chrom}:{pos}:{ref}:{alt}"

    chosen = random.choices(CONSEQUENCES, weights=[w for _, _, w in CONSEQUENCES], k=1)[0]
    consequence, impact, _ = chosen

    # Quality
    dp = random.randint(15, 80)
    gq = random.randint(30, 99)
    if dp < 20 or gq < 40:
        call_confidence = "low"
    elif dp < 30 or gq < 60:
        call_confidence = "medium"
    else:
        call_confidence = "high"

    is_imputed = random.random() < 0.15
    origin = "imputed" if is_imputed else "observed"
    imputation_r2 = round(random.uniform(0.85, 1.0), 3) if is_imputed else None
    imputation_panel = "TOPMed-r3" if is_imputed else None

    # Genotype
    zyg_roll = random.random()
    if zyg_roll < 0.05:
        gt, zygosity = [0, 0], "hom_ref"
    elif zyg_roll < 0.75:
        gt, zygosity = [0, 1], "het"
    else:
        gt, zygosity = [1, 1], "hom_alt"

    # Population frequency
    af = round(random.expovariate(50), 5)
    af = min(af, 0.5)
    gnomad_af = af
    gnomad_af_popmax = min(round(af * random.uniform(1.0, 1.5), 5), 0.5)
    is_rare = (gnomad_af_popmax < 0.01) if gnomad_af_popmax is not None else True

    # ClinVar
    clinvar_sig = weighted_choice(CLINVAR_VALUES)
    has_conflicts = clinvar_sig == "Conflicting_interpretations" or (
        clinvar_sig in ("Pathogenic", "Likely_pathogenic") and random.random() < 0.10
    )
    review_stars = random.choice([0, 1, 2, 2, 3, 3]) if clinvar_sig else None
    submitters = random.randint(1, 12) if clinvar_sig else None
    conflict_summary = None
    if has_conflicts:
        conflict_summary = random.choice(["P_vs_LB", "VUS_vs_LP", "VUS_vs_LB"])
    clinvar_id = f"VCV{random.randint(1, 999999):09d}" if clinvar_sig else None

    # Predictions (only meaningful for missense)
    is_missense = consequence == "missense_variant"
    cadd = round(random.uniform(3, 35), 1) if random.random() < 0.7 else None
    revel = round(random.uniform(0, 1), 3) if is_missense and random.random() < 0.6 else None
    alphamissense = round(random.uniform(0, 1), 3) if is_missense and random.random() < 0.5 else None
    spliceai = round(random.uniform(0, 1), 3) if random.random() < 0.1 else None

    # consensus_damaging rule: ≥2 of REVEL>0.75, AlphaMissense>0.564, CADD>20
    if is_missense:
        votes = sum([
            revel is not None and revel > 0.75,
            alphamissense is not None and alphamissense > 0.564,
            cadd is not None and cadd > 20.0,
        ])
        consensus_damaging = votes >= 2
    else:
        consensus_damaging = False

    # is_actionable
    is_actionable = (
        gene_symbol in ACMG_GENES
        and clinvar_sig in ("Pathogenic", "Likely_pathogenic")
        and (review_stars or 0) >= 2
    )

    # is_pgx
    is_pgx = gene_symbol in PGX_GENES

    # GWAS associations (sparse)
    is_gwas_hit = random.random() < 0.05
    if is_gwas_hit:
        traits = [random.choice([
            "caffeine_consumption", "caffeine_consumption", "coffee_intake", "chronotype",
            "BMI", "height", "type_2_diabetes", "LDL_cholesterol",
            "alzheimer_disease", "cardiovascular_disease",
        ])]
        effect_size = round(random.uniform(-0.3, 0.3) if random.random() < 0.6 else random.uniform(0.7, 1.8), 3)
        effect_type = "beta" if abs(effect_size) < 0.5 else "odds_ratio"
        # effect_allele is mandatory when effect_size is set
        effect_allele = random.choice([ref, alt])
        ci_lower = round(effect_size - random.uniform(0.05, 0.15), 3)
        ci_upper = round(effect_size + random.uniform(0.05, 0.15), 3)
        p_value = round(random.uniform(1e-12, 1e-7), 12)
        sample_size = random.choice([50000, 100000, 250000, 500000])
        study_pmids = [str(random.randint(20000000, 39999999))]
    else:
        traits = None
        effect_size = effect_type = effect_allele = None
        ci_lower = ci_upper = p_value = sample_size = study_pmids = None

    # clinical_grade: actionable OR PGx OR (clinvar with stars >= 2)
    clinical_grade = (
        is_actionable
        or is_pgx
        or (clinvar_sig in ("Pathogenic", "Likely_pathogenic", "Likely_benign", "Benign")
            and (review_stars or 0) >= 2)
    )

    return {
        "variant_id": variant_id,
        "chrom": chrom,
        "pos": pos,
        "ref": ref,
        "alt": alt,
        "variant_type": "SNV",
        "rsid": f"rs{random.randint(1000000, 999999999)}" if random.random() < 0.7 else None,
        "quality": {
            "call_confidence": call_confidence,
            "origin": origin,
            "imputation_r2": imputation_r2,
            "imputation_panel": imputation_panel,
            "dp": dp,
            "gq": gq,
        },
        "genotype": {
            "gt": gt,
            "phased": False,
            "zygosity": zygosity,
            "allele_balance": round(random.uniform(0.4, 0.6), 3) if zygosity == "het" else None,
        },
        "gene": {
            "symbol": gene_symbol,
            "ensembl_id": f"ENSG{random.randint(0, 99999999):011d}",
            "hgnc_id": f"HGNC:{random.randint(1, 50000)}",
            "biotype": "protein_coding",
            "is_canonical": True,
        },
        "consequence": {
            "most_severe": consequence,
            "impact": impact,
            "hgvsc": f"c.{random.randint(1, 5000)}{ref}>{alt}",
            "hgvsp": f"p.{random.choice(['Arg', 'Lys', 'Glu', 'Val', 'Ala'])}"
                    f"{random.randint(1, 1000)}"
                    f"{random.choice(['His', 'Gln', 'Asp', 'Met', 'Thr'])}"
                    if is_missense else None,
            "all_annotations": None,  # could expand
        },
        "population_frequency": {
            "gnomad_af": gnomad_af,
            "gnomad_af_popmax": gnomad_af_popmax,
            "gnomad_af_nfe": round(gnomad_af * random.uniform(0.7, 1.3), 5),
            "gnomad_af_eas": round(gnomad_af * random.uniform(0.5, 1.5), 5),
            "gnomad_af_afr": round(gnomad_af * random.uniform(0.3, 2.0), 5),
            "gnomad_af_sas": round(gnomad_af * random.uniform(0.6, 1.4), 5),
            "gnomad_af_amr": round(gnomad_af * random.uniform(0.5, 1.5), 5),
            "is_rare": is_rare,
        },
        "pathogenicity": {
            "clinvar_significance": clinvar_sig,
            "clinvar_has_conflicts": has_conflicts,
            "clinvar_conflict_summary": conflict_summary,
            "clinvar_review_stars": review_stars,
            "clinvar_submitters_count": submitters,
            "clinvar_id": clinvar_id,
            "is_actionable": is_actionable,
        },
        "predictions": {
            "cadd_phred": cadd,
            "revel": revel,
            "alphamissense": alphamissense,
            "spliceai_max": spliceai,
            "polyphen": None,
            "sift": None,
            "consensus_damaging": consensus_damaging,
        },
        "pharmacogenomics": {
            "is_pgx": is_pgx,
            "contributes_to_gene": gene_symbol if is_pgx else None,
        },
        "trait_associations": {
            "is_gwas_hit": is_gwas_hit,
            "traits": traits,
            "effect_size": effect_size,
            "effect_type": effect_type,
            "effect_allele": effect_allele,
            "ci_lower": ci_lower,
            "ci_upper": ci_upper,
            "p_value": p_value,
            "sample_size": sample_size,
            "study_pmids": study_pmids,
        },
        "clinical_grade": clinical_grade,
    }


# Generate ~25 variants per gene
all_variants = []
gene_stats = {}

for gene_symbol, gene_chrom, start, end, _category in GENES:
    n = random.randint(15, 35)
    positions = sorted(random.sample(range(start, end + 1), min(n, end - start)))
    for pos in positions:
        all_variants.append(make_variant_row(gene_chrom, pos, gene_symbol, gene_chrom, True))

print(f"Generated {len(all_variants)} variants across {len(GENES)} genes")

# Group by chromosome and write hive-partitioned parquet
variants_by_chrom = {}
for v in all_variants:
    variants_by_chrom.setdefault(v["chrom"], []).append(v)

variants_dir = OUT / "variants.parquet"
variants_dir.mkdir()

# Define schema explicitly so nullability is correct
import pyarrow.parquet as pq

def variants_to_table(rows):
    return pa.Table.from_pylist(rows)

for chrom, rows in sorted(variants_by_chrom.items()):
    chrom_dir = variants_dir / f"chrom={chrom}"
    chrom_dir.mkdir()
    # Drop the chrom column since it's encoded in the path (hive)
    rows_for_partition = [{k: v for k, v in r.items() if k != "chrom"} for r in rows]
    table = pa.Table.from_pylist(rows_for_partition)
    pq.write_table(table, chrom_dir / "part-0000.parquet", compression="zstd")

# ---------- pharmacogenomics.parquet ----------

PGX_DIPLOTYPES = {
    "CYP2D6": ("*1/*4", "intermediate metaboliser", 1.0,
               ["codeine", "tramadol", "tamoxifen", "fluoxetine", "paroxetine"], "A"),
    "CYP2C19": ("*1/*2", "intermediate metaboliser", 1.0,
                ["clopidogrel", "voriconazole", "omeprazole", "escitalopram"], "A"),
    "CYP2C9": ("*1/*1", "normal metaboliser", 2.0,
               ["warfarin", "phenytoin", "celecoxib"], "A"),
    "VKORC1": ("rs9923231 G/A", "intermediate sensitivity", None,
               ["warfarin"], "A"),
    "TPMT": ("*1/*1", "normal metaboliser", 2.0,
             ["azathioprine", "mercaptopurine", "thioguanine"], "A"),
    "DPYD": ("Reference/Reference", "normal metaboliser", 2.0,
             ["fluorouracil", "capecitabine"], "A"),
    "SLCO1B1": ("*1/*5", "decreased function", None,
                ["simvastatin"], "A"),
}

pgx_rows = []
for gene, (diplotype, phenotype, activity, drugs, level) in PGX_DIPLOTYPES.items():
    pgx_rows.append({
        "gene_symbol": gene,
        "diplotype": diplotype,
        "phenotype": phenotype,
        "activity_score": activity,
        "copy_number": 2 if gene in ("CYP2D6",) else None,
        "cpic_level": level,
        "affected_drugs": drugs,
        "guideline_url": f"https://cpicpgx.org/guidelines/?genes={gene}",
        "caller": "pharmcat",
        "caller_version": "2.10.0",
    })
pgx_table = pa.Table.from_pylist(pgx_rows)
pq.write_table(pgx_table, OUT / "pharmacogenomics.parquet", compression="zstd")

# ---------- gene_index.parquet ----------

gene_index_rows = []
for gene_symbol, gene_chrom, start, end, _ in GENES:
    gene_variants = [v for v in all_variants if v["gene"]["symbol"] == gene_symbol]
    if not gene_variants:
        continue
    actionable = sum(1 for v in gene_variants if v["pathogenicity"]["is_actionable"])
    pgx_count = sum(1 for v in gene_variants if v["pharmacogenomics"]["is_pgx"])
    gene_index_rows.append({
        "gene_symbol": gene_symbol,
        "chrom": gene_chrom,
        "start_pos": min(v["pos"] for v in gene_variants),
        "end_pos": max(v["pos"] for v in gene_variants),
        "variant_count": len(gene_variants),
        "actionable_count": actionable,
        "pgx_count": pgx_count,
    })
gi_table = pa.Table.from_pylist(gene_index_rows)
pq.write_table(gi_table, OUT / "gene_index.parquet", compression="zstd")

# ---------- prs.parquet ----------

PRS_TRAITS = [
    ("BMI", 56.3, 0.234, "PGS000027", "2024-08-15"),
    ("LDL_cholesterol", 72.1, 0.412, "PGS000061", "2025-02-10"),
    ("type_2_diabetes", 38.7, -0.118, "PGS000036", "2024-11-22"),
    ("coronary_artery_disease", 64.5, 0.287, "PGS000018", "2025-01-08"),
    ("alzheimer_disease", 41.2, -0.064, "PGS001775", "2024-09-30"),
    ("height", 67.8, 0.341, "PGS000297", "2025-03-12"),
    ("schizophrenia", 49.3, 0.012, "PGS000709", "2024-07-19"),
    ("breast_cancer", 58.9, 0.156, "PGS000004", "2025-02-28"),
]

prs_rows = []
for trait, percentile, score, source, date in PRS_TRAITS:
    contributing = random.sample(
        [v["variant_id"] for v in all_variants if random.random() < 0.3],
        k=min(50, len(all_variants))
    )
    prs_rows.append({
        "trait": trait,
        "score_value": score,
        "percentile": percentile,
        "reference_population": "EUR",
        "training_source": source,
        "training_date": date,
        "contributing_variants": contributing,
        "model_type": "linear",
    })
prs_table = pa.Table.from_pylist(prs_rows)
pq.write_table(prs_table, OUT / "prs.parquet", compression="zstd")

# ---------- schema.json ----------

# Copy the spec's schema.json
schema_src = Path("/home/claude/genome-skill/reference/schema_v1_0_0.json")
schema_dst = OUT / "schema.json"
shutil.copy(schema_src, schema_dst)

# ---------- findings.json ----------

actionable_findings = [
    {
        "variant_id": v["variant_id"],
        "gene": v["gene"]["symbol"],
        "hgvsp": v["consequence"]["hgvsp"],
        "clinvar_significance": v["pathogenicity"]["clinvar_significance"],
        "review_stars": v["pathogenicity"]["clinvar_review_stars"],
        "category": "ACMG SF v3.2 secondary finding",
    }
    for v in all_variants
    if v["pathogenicity"]["is_actionable"]
]

pgx_findings = [
    {
        "gene": row["gene_symbol"],
        "diplotype": row["diplotype"],
        "phenotype": row["phenotype"],
        "affected_drugs": row["affected_drugs"],
        "cpic_level": row["cpic_level"],
    }
    for row in pgx_rows
]

findings_doc = {
    "schema_version": "1.0.0",
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "actionable_findings": actionable_findings,
    "pharmacogenomic_findings": pgx_findings,
    "summary": {
        "total_variants": len(all_variants),
        "actionable_count": len(actionable_findings),
        "pgx_genes_called": len(pgx_findings),
        "polygenic_scores": len(prs_rows),
    },
}
(OUT / "findings.json").write_text(json.dumps(findings_doc, indent=2, default=str))

# ---------- manifest.json ----------

# Compute hashes after all data files are written
def file_or_dir_hash(p):
    return sha256_dir(p) if p.is_dir() else sha256_file(p)

def file_or_dir_size(p):
    if p.is_dir():
        return sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
    return p.stat().st_size

# Stable canonical ACMG SF v3.2 hash (would be the real list in production)
acmg_canonical_hash = hashlib.sha256(
    "\n".join(sorted(ACMG_GENES)).encode() + b"\n"
).hexdigest()

manifest = {
    "schema_version": "1.0.0",
    "pipeline_version": "synthetic-bundle-generator-1.0.0",
    "genome_build": "GRCh38",
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "annotation_sources": {
        "vep": "111",
        "clinvar": "2026-04",
        "gnomad": "4.1",
        "cadd": "1.7",
        "revel": "1.3",
        "alphamissense": "1.0",
        "spliceai": "1.3",
        "acmg_sf_list": "v3.2",
        "cpic_guidelines": "2026-03",
    },
    "consensus_definitions": {
        "is_rare": {
            "rule": "gnomad_af_popmax < 0.01; null AF treated as rare",
            "threshold": 0.01,
            "population": "gnomad_af_popmax",
            "null_treatment": "rare",
        },
        "is_actionable": {
            "rule": "gene ∈ ACMG SF v3.2 AND clinvar_significance ∈ {Pathogenic, Likely_pathogenic} AND clinvar_review_stars >= 2",
            "gene_list": "ACMG_SF_v3.2_subset",
            "gene_list_sha256": acmg_canonical_hash,
            "significance_set": ["Pathogenic", "Likely_pathogenic"],
            "min_review_stars": 2,
        },
        "consensus_damaging": {
            "rule": "≥2 of REVEL/AlphaMissense/CADD exceed thresholds, missense only",
            "applies_to": ["missense_variant"],
            "tools": [
                {"name": "REVEL", "field": "predictions.revel", "threshold": 0.75},
                {"name": "AlphaMissense", "field": "predictions.alphamissense", "threshold": 0.564},
                {"name": "CADD", "field": "predictions.cadd_phred", "threshold": 20.0},
            ],
            "aggregation": "at_least_n",
            "n": 2,
        },
        "clinical_grade": {
            "rule": "true iff backed by ACMG SF, CPIC, or ClinVar at >=2 review stars",
            "qualifying_sources": [
                {"source": "ACMG_SF_v3.2", "minimum_evidence": "gene_membership"},
                {"source": "CPIC", "minimum_evidence": "level_A_or_B"},
                {"source": "ClinVar", "minimum_evidence": "review_stars>=2"},
            ],
        },
    },
    "normalization": "bcftools norm -f GRCh38.fa --atomize",
    "files": {},
}

# Hash every output file/dir except manifest itself
for p in sorted(OUT.iterdir()):
    if p.name == "manifest.json":
        continue
    rel = p.name
    if p.is_dir():
        # For variants.parquet directory, also count rows
        if p.name == "variants.parquet":
            row_count = len(all_variants)
        else:
            row_count = None
    else:
        # Count rows for parquet files
        if p.suffix == ".parquet":
            row_count = pq.read_table(p).num_rows
        else:
            row_count = None
    manifest["files"][rel] = {
        "sha256": file_or_dir_hash(p),
        "rows": row_count,
        "bytes": file_or_dir_size(p),
    }

(OUT / "manifest.json").write_text(json.dumps(manifest, indent=2, default=str))

print(f"\nBundle written to: {OUT}")
print(f"Files:")
for p in sorted(OUT.rglob("*")):
    if p.is_file():
        rel = p.relative_to(OUT)
        size = p.stat().st_size
        print(f"  {rel}  ({size:,} bytes)")
