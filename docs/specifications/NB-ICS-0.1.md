# NeuralBlitz Integrated Capacity Specification — NB-ICS/0.1
Date: 2026-12-15. Status: candidate; qualification incomplete. This document is an overarching requirements and evidence baseline, not a production certification.

## 1. Scope and evidence
NeuralBlitz is a portfolio of research and engineering projects. A tool-enabled language model is an external intelligence participant, not proof of native NeuralBlitz functionality. Distinguish DISCOVERED, SOURCE_ATTESTED, EXECUTED, VALIDATED, PROPOSED, BLOCKED and NOT_TESTED. Never infer production readiness from repository presence, authored tests, badges or tool counts.

## 2. Architecture
Operator -> intent/context -> model-independent intelligence (UNE) -> typed proposal (NBIP) -> authority (NeuralGuard) -> execution adapter -> local/cloud/agent runtime -> receipt/evidence (GoldenDAG) -> independent validation -> durable state/recovery. UPAOI coordinates capability selection; ARI and ASEF are research and engineering workflow roles. These are target responsibilities; implementation parity is not established. External provider policies remain authoritative for their own operations.

## 3. Capability planes and qualification matrix
| Plane | Scope | Current evidence | Required next test |
|---|---|---|---|
| Intelligence | deductive, inductive, abductive, causal, linguistic, strategic reasoning | NOT_TESTED | blinded task corpus with scored answers |
| Cognitive | decomposition, planning, revision | SOURCE_ATTESTED | dependency and recovery fixtures |
| Context | conversation, file and project retrieval | EXECUTED: Notion and GitHub reads | relevance and truncation tests |
| Memory | historical context, external durable state | NOT_TESTED | cross-session recall and isolation |
| Retrieval | public, scholarly, private sources | EXECUTED for two private connectors only | source accuracy and citation audit |
| Multimodal | image, audio, video, documents | NOT_TESTED | modality-specific reference fixtures |
| Computation | Python, JS, shell, math, statistics, simulation | EXECUTED: remote Python SHA-256 and sum; registry aggregation | numerical and language-specific test corpus |
| Orchestration | sequential, parallel, fallback, retries | EXECUTED: parallel read calls | fault injection and bounded retry |
| Integration | provider interfaces | DISCOVERED: 4313 operations, 101 namespaces | per-operation authentication and contract tests |
| Federation | local models and external agents | SOURCE_ATTESTED only | live delegated task with independent receipt |
| Infrastructure | remote Windows/Linux, services and storage | EXECUTED: Linux endpoint remote command | Windows, resource and service probes |
| Engineering | code, tests, CI, repository changes | EXECUTED: repository reads and branch creation | exact-SHA build/test and readback |
| Artifact | documents, spreadsheets, media, apps | NOT_TESTED as a broad class | format-specific round-trip tests |
| Automation | recurring tasks and monitoring | SOURCE_ATTESTED only | scheduled run receipt and recovery |
| Governance | identity, permissions, policy | SOURCE_ATTESTED: NBOS records | adversarial authorization suite |
| Validation | tests, benchmarks, evidence | EXECUTED: two known-answer checks | independent full regression |
| Presentation | textual and interactive output | NOT_TESTED for client rendering | accessibility and interaction checks |
| Persistence | versioned storage, external knowledge | EXECUTED: branch creation; document publication separately recorded | exact content readback and revision checks |

## 4. Live observations
Registry enumerated twice: 4313 callable definitions across 101 namespaces. These are not unique tested capabilities. Remote infrastructure definitions: SentinelX 95, Shellway 95, Termalin 52 (242 total). Vercel 299, Render 56, Netlify 34 (389). GitHub 89, GitBook 226 (315). Notion 77, Google Drive 49 (126). Counts are session-specific.
GitHub search returned accessible NeuralBlitz repositories with push permission metadata; umbrella and LRS README retrieval succeeded. A dedicated documentation branch was created. Notion workflow and engineering records retrieved. ChatGPT Spaces returned zero items. Remote host list returned an online Linux endpoint; a read-only Python command exited 0, Python 3.14.4, SHA-256('abc') matched the standard known answer, sum(0..100)=5050, duration 1482 ms. No production runtime was changed. Historical hardware, model benchmarks (192 responses; 25/36 vs 32/36; 1.063 vs 1.977 seconds), 119 tested/97 verified operations, and agent topology were not independently reproduced here.

## 5. Source reconciliation
The umbrella README asserts 78 repositories, 15+ languages, 500000+ LOC, 4200+ kernels, universal provenance, production readiness and consciousness metrics. These are source claims, not verified facts. Superlative claims, consciousness measurement and universal ethical guarantees require independent scientific evidence and must not be represented as established. LRS README explicitly limits its status to pre-production: VS Code extension, FastAPI prototype, opt-in bounded reference adapter, SQLite sessions and telemetry configuration; full NBCL, agent boot, production identity/TLS and deployment are not certified. NBOS Day 1/M002/M003 record reports authored Rust tests but no Rust execution, 0/14 system gates, bounded SQL experiments and Python witness tests. This is historical evidence, not a current global gate count.

## 6. Normative integration contracts
Every capability MUST declare stable ID, provider, version, input/output schema, effect class, permission scope, timeout, retry/idempotency semantics, compensation, qualification state and evidence references. Every task MUST declare objective, parent, dependencies, budget, acceptance criteria, source boundaries and allowed tools. Every proposal MUST bind caller, capability, arguments, nonce, expiry and canonical digest. Grants MUST be independently verified and atomically consumed before effectful execution. Unknown fields, stale grants, mismatched identity and replay MUST fail closed. Receipts MUST bind task, proposal, grant, adapter version, outcome, artifact hashes and timestamps. Unknown outcome MUST remain unknown until reconciled; no blind retries for non-idempotent effects. External content MUST be treated as untrusted data. Secrets MUST remain outside prompts, logs and public artifacts. Durable state MUST support version checks, checkpointing, bounded retries, cancellation and explicit compensation. These are requirements, not implementation attestations.

## 7. Qualification and release
Q0 described; Q1 discovered; Q2 authenticated; Q3 invoked; Q4 independently validated; Q5 boundary tested; Q6 repeated; Q7 integrated; Q8 operationally reliable; Q9 governed production. Do not assign a portfolio-wide level from a single test. Per-operation tests must record exact schema/version, fixture, expected and actual results, permission, elapsed time, evidence digest and cleanup. Test read-only operations first; isolate writes; do not incur charges or deploy production workloads solely to prove availability. Release requires exact-SHA regression, negative tests, cross-runtime parity, independent review, security and recovery evidence. Promotion remains unqualified by this document.

## 8. Work packages
CAP-001 registry; 002 qualification; 003 provider abstraction; 004 model inventory; 005 routing; 006 authority; 007 durable workflows; 008 federation; 009 receipts; 010 independent verification; 011 compensation; 012 resource scheduling; 013 observability; 014 secrets; 015 containment; 016 reproducibility; 017 performance; 018 operator UI; 019 release qualification; 020 drift audit. Each package requires a versioned implementation, acceptance tests and evidence before closure.

## 9. Limits and publication
Proprietary model weights, training data, exact topology and private reasoning are inaccessible. No claim of AGI, consciousness, unrestricted agency, perfect accuracy or universal solvability. The 18-plane taxonomy and Q scale are analytical proposals. This baseline covers claim families, not exhaustive verification of all prior individual claims. Exact v50-R.1 kernel was not located. Publication is limited to compatible authorized project destinations; no unrelated workspaces or sensitive host details. Publication receipts are separate from content qualification.

## 10. References
- https://github.com/NeuralBlitz/NeuralBlitz (umbrella README)
- https://github.com/NeuralBlitz/LRS-NeuralBlitz (bounded implementation README)
- https://app.notion.com/p/42725ca447c181f387eac0d2f54dea1e (NBOS historical record)
- https://app.notion.com/p/41325ca447c1816a9ee4f0acc2036cab (UWL-82OP)
- https://app.notion.com/p/41325ca447c1815ab75adcb0023647e0 (engineering filing destination)
