---
name: feverkit-security-gate
description: Prevent insecure AI-produced changes before release.
---

# Security Gate

Use this skill when the task matches its purpose. Adapt to the project; it is guidance, not executable code.

1. Verify authn/authz, least-privilege RBAC, tenant isolation and secure defaults.
2. Search for secrets in working tree and history; never print credentials into reports.
3. Validate input, upload constraints, rate limits, CORS, CSRF, SSRF and path traversal as applicable.
4. Audit dependency versions, install hooks, lockfiles and container configurations.
5. Review migration/backup, logs and observability, incident and rollback plans.
6. Use current scanners suitable for the stack: Gitleaks, Semgrep, Trivy, Promptfoo where relevant.
7. No scanner guarantees safety: document outstanding risks and require human review for production release.


# Application security release gate

Run this only for relevant code/configuration and authorized environments. Start from the actual stack, trust boundaries, dependency versions and data flow; prioritize high-impact failures. Review source/configuration and use small deterministic local tests with synthetic accounts/data. Never scan a third party, load-test production, extract real secrets, exploit a live service or run destructive tests. A finding needs a reachable path, affected component, impact, evidence and remediation.

## 20 defensive checks

| ID | Risk and applicability | Required control and evidence |
| --- | --- | --- |
| S01 | HTTP/2 resource exhaustion, if HTTP/2 terminates at the edge | Check patched proxy/server versions and resource/stream limits against vendor guidance; inspect configuration, no flood testing. |
| S02 | Authentication cache/input truncation, if cached or delegated identity | Verify maintained identity provider patches and unambiguous identity/cache keys; check distinct synthetic long and short accounts cannot share authentication state. The 52-character case was specific to Okta AD/LDAP, not a universal username limit. |
| S03 | SAML assertions | Use maintained validators; verify signature on the expected assertion, issuer, audience, expiry, destination and replay protection; reject invalid fixtures. |
| S04 | OAuth/OIDC identity linking | Require validated issuer+subject, state/nonce/PKCE where applicable, exact redirect policy, and verified identity before linking; deny unverified or mismatched synthetic account links. |
| S05 | GraphQL query cost and aliases | Enforce depth/cost/batch limits and authorization per resolver/object, including aliases; verify local budget rejection. |
| S06 | MFA code replay | Atomically consume valid codes once, set expiry and attempt budgets; confirm duplicate use is rejected. |
| S07 | ReDoS | Prefer bounded input and safe regex engines/patterns; use small bounded runtime tests and inspect vulnerable dependencies. |
| S08 | JWT algorithm/key confusion | Explicitly allow supported algorithms and trusted keys; verify issuer/audience/expiry and reject invalid signatures, unexpected algorithms and key types. |
| S09 | HTTP request parsing inconsistencies | Keep edge and backend patched; reject ambiguous framing at the boundary and validate consistent proxy/backend parsing with owned local fixtures. |
| S10 | Cache poisoning or data leakage | Define cache keys and trust only approved headers; never publicly cache private/authenticated responses; check separation with synthetic users. |
| S11 | Spoofed client IP | Configure explicit trusted proxies and drop untrusted forwarded headers; test rate-limit/authorization decisions with synthetic proxy fixtures. |
| S12 | Database views and row-level security | Inspect permissions, view ownership and executing roles; where supported and appropriate use invoker security, and prove tenant separation as least-privileged roles. |
| S13 | Weak token randomness | Use maintained cryptographic RNG for secrets/tokens, not Math.random or general-purpose RNG; inspect generation, expiry and storage. |
| S14 | Timing side channels | Use library constant-time comparisons for secret material; inspect branching and avoid claiming that a noisy timing test proves safety. |
| S15 | Padding oracle | Prefer authenticated encryption with vetted libraries, strict verification and uniform error handling; verify invalid ciphertext is rejected without disclosure. |
| S16 | Prototype pollution (JavaScript) | Validate object schemas, avoid unsafe merging of untrusted objects, protect dangerous keys and patch dependencies; confirm input cannot modify shared defaults. |
| S17 | Template injection | Keep templates trusted and static, treat user input only as data; verify rendering is inert with safe fixtures. |
| S18 | XML external entities | Disable external entity resolution and unnecessary DTD/network/file access; demonstrate blocked external resolution using isolated fixtures, not sensitive files. |
| S19 | WebSocket hijacking | Enforce WSS, allowed origins, session lifecycle, and message-level authorization; verify unauthorized origins/users cannot access synthetic data. |
| S20 | Unicode identity confusion | Define consistent canonicalization and collision policy across signup and login; test equivalent/confusable identifiers without silently conflating distinct users. |

This is a focused checklist, not comprehensive. Also check broken object access, authorization/tenant isolation, injection, XSS, CSRF, SSRF, file/path handling, secrets, dependency/supply-chain risk, logging/privacy, and backups/rollback as applicable. For AI agents, check prompt injection boundaries, tool permissions, data exfiltration, output validation and resource/cost limits. Use OWASP ASVS to expand requirements based on risk.

## Evidence and release decision

Use one row per S01–S20 and additional relevant requirement: ID | applicability/component | PASS / FAIL / UNVERIFIED / N/A | evidence or reason | remediation/owner. N/A requires a stack-based reason; PASS requires an actual check. Do not equate scanner output or a passing build with a secure app. If tests cannot run, mark UNVERIFIED. Prioritize confirmed high/critical findings and material unverified controls as release blockers; explain risks and require an authorized human decision before production. Recheck affected rows after every fix. Keep credentials and real user data out of notes.

References: [OWASP ASVS 5.0](https://asvs.owasp.org/), [OWASP Cheat Sheet Series](https://cheatsheetseries.owasp.org/), [GraphQL](https://cheatsheetseries.owasp.org/cheatsheets/GraphQL_Cheat_Sheet.html), [SAML](https://cheatsheetseries.owasp.org/cheatsheets/SAML_Security_Cheat_Sheet.html), [WebSocket](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html), [Google Cloud HTTP/2 guidance](https://cloud.google.com/blog/products/identity-security/how-it-works-the-novel-http2-rapid-reset-ddos-attack), [Okta advisory](https://trust.okta.com/security-advisories/okta-ad-ldap-delegated-authentication-username/), [PostgreSQL view permissions](https://www.postgresql.org/docs/current/sql-createview.html).
