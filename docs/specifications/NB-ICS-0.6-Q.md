# NB-ICS/0.6-Q — Consolidated federation specification
Status: reference candidate, production promotion gated.
## Evidence
Nine pinned modules, 75/75 tests, 3.291 s, zero reported ResourceWarning, nine expected SHA-256 matches. Candidate: f7e62ce29b78dd55278a1e926b4a376557de1bfb. Earlier live experiment 0.6-M: LFM returned 288, Qwen returned 72, separately signed grants and receipts, six signatures verified in a separate process on the same host.
## Architecture
Intelligence proposes; authority signs; trusted adapter selects; execution consumes nonce; lease/fence controls completion; verification judges output; receipt and terminal state commit together. These mechanisms are demonstrated across reference modules, not yet one fully integrated service.
## Normative release requirements
Bind actual request and adapter identity to signed grant. Atomically consume nonce and acquire authenticated lease. Reject stale fence at completion and at external effect boundary where supported. Persist terminal state and signed receipt together. Link workflow-specific receipts to independently trusted head and count. Unknown effects require reconciliation, not automatic retry. Enforce global deadline and Windows process-tree containment. Persist enrolled public keys and revocation policy; isolate private signing keys. Independently reproduce candidate and verify evidence. Do not promote until all gates pass.
## Scope and exclusions
4313 advertised operations across 101 namespaces are discovery only. Four local models previously executed; 50 model entries last observed. No claim of production readiness, universal capability, independent trust or complete repository coverage. Live fenced execution, durable trust, distributed coding agents and cross-workspace publication remain outstanding.
