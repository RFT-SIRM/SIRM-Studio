# Commercial integration model

## 1. Product position

SIRM-Studio is the operator-facing integration layer for three independently maintained components:

- ARITHION — exact mathematical computing and proof-object verification primitives.
- SIRM-Core — task-contract enforcement, deterministic execution, evidence classification, and persistent audit outcomes.
- SIRM-Security — post-quantum key establishment, digital signatures, signed messages, and authenticated stream containers.

Studio connects these existing capabilities into a local workflow. Its initial value is a reproducible technical demonstration and integration starting point, not a claim of a finished enterprise product.

## 2. Credible initial offers

### Technical evaluation

Demonstrate a customer's bounded task through the existing supported operation set. Show the exact input, engine metadata, response, evidence class, and trace. Where keys are configured, produce a signed-and-sealed evidence package for a designated recipient.

### Controlled engineering or research pilot

Choose one narrow, reviewable workflow. Define:

- exact input schema and accepted operation set;
- expected result and independent reference checks;
- evidence class required for acceptance;
- customer-controlled key ownership and distribution;
- data retention, payload privacy, and audit export requirements;
- operator permissions, deployment boundary, and rollback procedure.

The pilot must not imply that exact rational arithmetic alone validates an entire financial, physical, or engineering model.

### Production integration

A production engagement requires additional implementation and independent review: authentication, authorization, user and tenant isolation, key lifecycle, monitored deployment, data protection, backup and recovery, incident response, availability objectives, and written license permissions for each applicable component.

## 3. Candidate application domains

Potential integration areas include quantitative research pipelines, reproducible engineering calculations with externally defined and validated models, regulated-document evidence workflows, and internal research operations.

These are candidate domains, not certified product claims. Current SIRM-Core capabilities are narrower than complete finance, structural-engineering, legal, or regulated-industry workflows. Do not market Studio as a validated banking ledger, trading engine, structural-safety certification system, or autonomous decision-maker.

## 4. What not to build into the initial product

- Do not advertise hosted or local model-provider connections until their adapters are implemented, tested, and documented.
- Do not claim zero model errors or universal mathematical correctness.
- Do not add a public hosted multi-tenant deployment before identity, authorization, tenant isolation, and key custody exist.
- Do not add customer-specific financial or engineering formulas as generic capabilities without a formal contract, independently specified tests, and appropriate domain review.
- Do not combine a benchmark score with a theorem or cryptographic assurance claim.

SIRM-Bench should be a separate reproducibility project with a published corpus, fixed provider/model identifiers, documented sampling, repeated runs, token and cost accounting, refusal scoring, and executable evaluation scripts. It is not part of this initial repository.

## 5. Licensing model

Current component boundaries:

| Component | Current license | Consequence |
|---|---|---|
| SIRM-Studio | BUSL-1.1, Additional Use Grant None | Source-available; production rights require a separate grant where applicable. |
| SIRM-Core | BUSL-1.1, Additional Use Grant None | Separate licensed work; its terms continue to apply. |
| SIRM-Security | BUSL-1.1, Additional Use Grant None | Separate licensed work; its terms continue to apply. |
| ARITHION | Apache-2.0 | Remains independently licensed; Studio and Core do not relicense it. |

Each released version may have its own license parameters and change date. Read the actual LICENSE file for every component version used. Public repository visibility, installation, and a technical evaluation do not themselves grant production rights.

No customer pricing, legal entity, support commitment, commercial email, or production entitlement is invented in this repository. Those terms must be designated and documented separately by the licensor.
