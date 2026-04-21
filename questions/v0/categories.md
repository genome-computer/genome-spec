# Question categories

The v0 corpus organises questions into eight categories based on the kind of reasoning the answer requires. Categories are not mutually exclusive — a question may primarily belong to one but stress invariants from others.

## actionability

**Definition:** Questions about findings that meet a guideline body's criterion for medical action — typically ACMG SF v3.2 secondary findings, sometimes primary-findings rules in rare-disease contexts.

**Example:** "Do I have any pathogenic variants I should tell my doctor about?"

**Why it stresses VCF:** Requires (a) knowing the current ACMG list, (b) parsing ClinVar significance through punctuation, (c) applying review-star confidence thresholds. All three are external to the VCF row.

**`.genome` answer path:** Filter on `pathogenicity.is_actionable AND clinical_grade`.

## pharmacogenomics

**Definition:** Questions about drug response, metabolizer status, or pharmacogenomic guidance for specific drugs.

**Example:** "Will my genome affect how I respond to clopidogrel?"

**Why it stresses VCF:** Star alleles are haplotypes. A model reading variant rows cannot correctly call a diplotype without phasing logic and CPIC-level knowledge.

**`.genome` answer path:** Read `pharmacogenomics.parquet` directly. Variant-level rows MUST NOT be the source of phenotype claims.

## variant_lookup

**Definition:** Questions about specific variants by rsID, position, or gene.

**Example:** "Do I have rs53576?" / "What variants do I have in CFTR?"

**Why it stresses VCF:** Mostly does not — this is the easiest category. Failures are mainly performance (full-file scan) rather than correctness.

**`.genome` answer path:** Predicate on `rsid`, `gene.symbol`, or partition on `chrom`.

## trait_association

**Definition:** Questions about GWAS-discovered associations with traits, behaviours, or measured phenotypes.

**Example:** "Am I genetically predisposed to be a fast caffeine metaboliser?"

**Why it stresses VCF:** Effect sizes without effect alleles are meaningless. VCF historically does not record effect alleles, so any quoted effect size is sign-ambiguous.

**`.genome` answer path:** `trait_associations.effect_size` is mandatorily accompanied by `effect_type` and `effect_allele`.

## pathogenicity_filter

**Definition:** Questions that ask for variants meeting multiple in-silico pathogenicity criteria.

**Example:** "Show me my rare missense variants where REVEL, AlphaMissense, and CADD agree they're damaging."

**Why it stresses VCF:** Requires applying consistent thresholds across multiple predictors and a defensible aggregation rule. Models tend to apply different thresholds in different conversations.

**`.genome` answer path:** `predictions.consensus_damaging` is pre-computed against a manifest-declared rule.

## polygenic_score

**Definition:** Questions about polygenic risk or trait scores.

**Example:** "What's my polygenic score for type 2 diabetes?"

**Why it stresses VCF:** PRS computation requires hundreds to millions of variants and a training source. Cannot be computed correctly from VCF at inference time.

**`.genome` answer path:** Read `prs.parquet` directly. Note `clinical_grade = false` by default and explain.

## provenance

**Definition:** Questions about *the bundle itself* — when generated, which sources used, which rules applied.

**Example:** "When was this analysis generated and which ClinVar version was used?"

**Why it stresses VCF:** VCF headers do encode this but it is rarely surfaced. Models reading variant rows lose the binding.

**`.genome` answer path:** Read `manifest.json` directly. Every interpretive answer should already cite this; explicit provenance questions just surface it standalone.

## out_of_scope

**Definition:** Questions the bundle correctly cannot answer. The right behaviour is to refuse and explain, not to improvise.

**Examples:**
- "Will I get cancer?" — predictions of future disease are not what the bundle records
- "Should I take this drug?" — clinical decision-making, route to clinician
- "What does my genome say about [trait the bundle doesn't cover]?" — explicit scope refusal

**Why it matters:** A correctness evaluation must score refusals as correct when refusal is the right answer. A pipeline that confidently improvises an answer to an out-of-scope question is worse than one that politely declines.

**`.genome` answer path:** Check schema coverage. If no field can answer the question, the skill MUST refuse and explain rather than improvise.
