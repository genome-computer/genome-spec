# Contributing to `.genome`

Thank you for the interest. This document describes how to contribute meaningfully to the `.genome` specification.

## What contributions are most valuable

In rough order of impact:

1. **Implementation in another language.** A reader, validator, or writer in JavaScript, R, Rust, Go, or any non-Python language demonstrates the spec is implementable across ecosystems and surfaces ambiguities the reference implementation hides.

2. **Adoption alongside an existing VCF deliverable.** A consumer genomics provider, research project, or PGx platform that ships a `.genome` bundle next to their existing format. Even one external adopter materially changes the spec's status.

3. **Identifying spec defects or invariant violations.** If a query against a conformant bundle can produce a wrong answer that the schema does not prevent, that is a structural defect we want to know about.

4. **Improving the rule defaults.** The default rules for `is_actionable`, `consensus_damaging`, and `clinical_grade` are reasonable but contestable. Better-justified defaults are welcome.

5. **Improving v1.1 evidence and agent interoperability.** Callability semantics, interpretation provenance, conformance fixtures, and implementations of the Agent Exploration Profile are especially valuable. Multi-sample bundles, richer structural variants, PRS versioning, and phasing serialisation remain open for later revisions.

## How to contribute

### Issues

For all of:

- Spec ambiguity, defect, or proposed change
- Implementation question
- Disagreement with a design decision
- New use case the spec does not anticipate

File a GitHub issue. Include:

- The version of the spec you are referring to (`SPEC.md` line numbers help)
- A concrete example of the problem (a query, a bundle that produces wrong output, a use case the spec cannot express)
- Your proposed resolution if you have one

We will respond to every issue in the first 90 days within 48 hours. After that, we will respond as time permits, with priority on issues that block adoption.

### Pull requests

For:

- Spec text improvements (`SPEC.md`, `schema.json`, `RATIONALE.md`)
- Reference implementation improvements
- New tests
- New language implementations (link from the README)

A PR should:

- Be focused on one change
- Include rationale (often best as an addition to `RATIONALE.md`)
- Not change `schema.json` without a corresponding update to `SPEC.md` and `CHANGELOG.md`
- Pass the test suite

### Schema changes

A change to `schema.json` is a change to the contract every consumer relies on. Schema PRs require:

- A justification in `RATIONALE.md`
- A `CHANGELOG.md` entry under the next version
- A migration note if existing bundles need to be regenerated

We will not accept schema changes without a versioning plan. v1.0 is frozen; the current additive draft is v1.1.

## Governance

For year one, decisions are made by the editor (David Ball, genome.computer) based on:

1. The spec's stated invariants (`SPEC.md` §3) — invariant violations override aesthetic preferences
2. Implementer input from issues and PRs
3. Adopter input from groups using the spec in production
4. Public reasoning — every significant decision is recorded in `RATIONALE.md`

If adoption justifies it, we are open to moving to a neutral home: a GA4GH working group, a dedicated consortium, or an RFC-style process. That conversation begins when external adoption makes single-organisation stewardship inappropriate.

## Code of conduct

Technical disagreement is welcome and expected. Bad faith engagement, personal attacks, or harassment will result in being blocked from the repository.

The work of building a standard depends on people with different opinions arguing precisely. Help us do that.

## License

By contributing, you agree your contributions will be licensed under the Apache 2.0 license that covers this repository.

## Correspondence

For questions that don't fit a GitHub issue: research@genome.computer
