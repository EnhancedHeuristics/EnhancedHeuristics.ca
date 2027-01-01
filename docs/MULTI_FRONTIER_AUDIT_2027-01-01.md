# Multi-Frontier Public-Readiness Audit — `EnhancedHeuristics.ca`

| Field | Value |
| :--- | :--- |
| **Repository** | `EnhancedHeuristics/EnhancedHeuristics.ca` |
| **Visibility** | Public |
| **Audit & Remediation Date** | `2027-01-01` |
| **Baseline SHA-256 OID** | `d71164441b1f1458843ed90f1af6b71b87e0f0d7bcad62e4c462b461f6a2f133` |
| **Git Object Format** | `sha256` (64-character OIDs, `core.autocrlf = false`) |
| **Participating Audit Streams** | `stream-carbon` (Security/CI/Crypto), `stream-neon` (Architecture/Tests/Validators), `stream-hydrogen` (Visibility/Docs/Branding), `stream-helium` (CSP/A11y/Hygiene/Legal) |

---

## 1. Per-Model Findings & Disposition

### 1.1 `stream-carbon` (Security, Hardening, Org Segregation, CI/Workflow & Crypto)

| ID | Sev | Citation | Finding Summary | Status | Resolution / Rationale |
| :--- | :---: | :--- | :--- | :---: | :--- |
| `CARBON-EHCA-01` | P1 | `.github/workflows/deploy.yml:44-53` | Dynamic `npx --yes wrangler@4.173.1` ran inside the step holding `CLOUDFLARE_API_TOKEN` without `--ignore-scripts` or a lockfile. | **FIXED** | Committed minimal `private: true` `package.json` + `package-lock.json` pinning `wrangler: "4.173.1"`, added `actions/setup-node` (SHA-pinned), ran `npm ci --ignore-scripts --no-audit --no-fund` in a zero-secret step (`NPM_CONFIG_IGNORE_SCRIPTS: "true"`), and invoked `./node_modules/.bin/wrangler` in the deploy step (`deploy.yml` allowlist staging keeps `package*.json` out of Pages). |
| `CARBON-EHCA-02` | P1 | `SECURITY.md` (repo root) | Missing repository-root `SECURITY.md` (`.well-known/security.txt` only). | **FIXED** | Added root `SECURITY.md` matching `.github/SECURITY.md` (`security@enhancedheuristics.ca` + GitHub PVR + RFC 9116 discovery) and enforced in `scripts/verify-site.py`. |
| `CARBON-EHCA-03` | P2 | `.gitignore:1-3`, `.github/workflows/ci.yml:26-30` | Incomplete `.gitignore` (missing `.env*`, keys, `node_modules/`) and `ci.yml` missing `python3 -O -m unittest`. | **FIXED / DEFERRED (ruff)** | Expanded `.gitignore` (`.env*`, `.dev.vars*`, `*.pem`, `*.key`, `node_modules/`, `.DS_Store`, `Thumbs.db`) and added `python3 -O -m unittest discover -s tests -v` to `.github/workflows/ci.yml`. `ruff check` is deferred until added to the org's `static-site-ci` baseline. |
| `CARBON-EHCA-04` | P3 | `brand/index.html:134`, `llms.txt:13`, `llms-full.txt:25` | Residual `(renamed from Eh-Intel)` notes on public surfaces. | **FIXED** | Removed `(renamed from Eh-Intel)` parentheticals from `brand/index.html`, `llms.txt`, and `llms-full.txt`. |

### 1.2 `stream-neon` (Architecture, Code Quality, Tests, Validators & Cross-Repo Contracts)

| ID | Sev | Citation | Finding Summary | Status | Resolution / Rationale |
| :--- | :---: | :--- | :--- | :---: | :--- |
| `NEON-EHCA-00` | — | `scripts/verify-site.py`, `tests/` | Baseline verification: `verify-site.py` PASSED and `10/10` unit tests PASSED with 0 errors and 0 segregation leaks. | **VERIFIED CLEAN** | Strengthened `scripts/verify-site.py` post-audit to also enforce root `SECURITY.md`, `CONTRIBUTING.md`, `NOTICE`, `.gitattributes`, full-length `LICENSE`, and `TitanHold` cross-org checks. |

### 1.3 `stream-hydrogen` (Public Visibility, Documentation, Onboarding & Branding)

| ID | Sev | Citation | Finding Summary | Status | Resolution / Rationale |
| :--- | :---: | :--- | :--- | :---: | :--- |
| `HYDRO-EHCA-01` | P0 | `LICENSE:1-14` vs. workspace `AGENTS.md:15` | `LICENSE` was a 14-line Apache-2.0 stub (missing full license text) and conflicted with `AGENTS.md:15` (`MIT`). | **FIXED** | Replaced `LICENSE` with the full 202-line Apache License 2.0 text (`Copyright 2026-2027 Andrew D. Paolucci / EnhancedHeuristics.ca`, matching `Eh/LICENSE` and `README.md`) and added `NOTICE`. (Root workspace `AGENTS.md:15` update is outside this repo's scope and tracked in Phase 3.) |
| `HYDRO-EHCA-02` | P1 | `SECURITY.md` (repo root) | Missing `SECURITY.md` at repository root. | **FIXED** | Added `SECURITY.md` and linked it from `README.md`. |
| `HYDRO-EHCA-03` | P1 | `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md` | Missing `CONTRIBUTING.md` and `CODE_OF_CONDUCT.md` at repository root. | **FIXED (CONTRIBUTING) / DEFERRED (CoC)** | Added `CONTRIBUTING.md` covering pure-static CSP, LF/BOM, and local verification; `CODE_OF_CONDUCT.md` uses the org-wide `.github/CODE_OF_CONDUCT.md` default. |
| `HYDRO-EHCA-04` | P1 | `index.html:253` | Stated `14 breach/advisory feeds`, conflating `23` vendor advisory feeds and `14` breach feeds. | **FIXED** | Updated `index.html:253` (and `llms.txt`, `llms-full.txt`) to `23 vendor advisory feeds, and 14 breach feeds`. |
| `HYDRO-EHCA-05` | P1 | `index.html:180-237`, `llms.txt:11-16`, `llms-full.txt:11-15` | `llms-full.txt` omitted `Eh-Ops` from `## Eh Suite`, and `index.html` + `llms*.txt` omitted `GraceHopper / Eh-Crucible / Eh-FlowMatic` listed in `.github/profile/README.md:36`. | **FIXED** | Aligned `## Eh Suite` across `index.html`, `llms.txt`, and `llms-full.txt` (`Eh`, `Eh-Ops`, `Eh-synology`, `Eh-level`, `Eh-unifi`, `GraceHopper / Eh-Crucible / Eh-FlowMatic`). |
| `HYDRO-EHCA-06` | P2 | `README.md:1-14` | Bare 14-line stub missing directory map, CSP architecture, local preview, and governance links. | **FIXED** | Expanded `README.md` with wordmark header, directory layout table, CSP notes, PowerShell/POSIX verification commands, and `SECURITY.md`/`CONTRIBUTING.md`/`LICENSE`/`NOTICE` links. |
| `HYDRO-EHCA-07` | P2 | `brand/index.html:134`, `llms.txt:13`, `llms-full.txt:25` | Residual `(renamed from Eh-Intel)` notes. | **FIXED** | Removed parentheticals. |
| `HYDRO-EHCA-08` | P3 | `NOTICE` (repo root) | Missing `NOTICE` file for Apache-2.0 attribution. | **FIXED** | Added `NOTICE` crediting `EnhancedHeuristics.ca` and Space Grotesk (`OFL-SpaceGrotesk.txt`). |

### 1.4 `stream-helium` (Static-Web CSP, A11y, SEO, File Hygiene & Legal)

| ID | Sev | Citation | Finding Summary | Status | Resolution / Rationale |
| :--- | :---: | :--- | :--- | :---: | :--- |
| `HELIUM-EHCA-01` | P1 | `LICENSE:1-14` | Incomplete 14-line Apache-2.0 stub. | **FIXED** | Replaced with full Apache License 2.0 text (`Copyright 2026-2027`). |
| `HELIUM-EHCA-02` | P2 | `.gitattributes` (repo root) | Missing `.gitattributes` LF/binary enforcement. | **FIXED** | Added `.gitattributes` (`* text=auto eol=lf`, binary rules for `.woff2`, `.png`, `.jpg`, `.ico`). |
| `HELIUM-EHCA-03` | P2 | `SECURITY.md`, `CONTRIBUTING.md`, `NOTICE` | Missing root governance files. | **FIXED** | Added `SECURITY.md`, `CONTRIBUTING.md`, and `NOTICE` (allowlist deploy staging in `deploy.yml` verified unaffected). |
| `HELIUM-EHCA-04` | P2 | `LICENSE:2`, `index.html:432`, `brand/index.html:208`, `404.html:81`, `sitemap.xml:5,9` | Copyright year `2026` and `sitemap.xml` `lastmod` `2026-12-31`. | **FIXED** | Updated copyright notices to `2026-2027` across `LICENSE`, `NOTICE`, `README.md`, `index.html`, `brand/index.html`, and `404.html`, and set `sitemap.xml` `lastmod` to `2027-01-01`. |
| `HELIUM-EHCA-05` | P2 | `.well-known/security.txt:6`, `index.html:2` | `security.txt` lists `Preferred-Languages: en, fr` while HTML pages are `lang="en-CA"`. | **DEFERRED** | `Preferred-Languages: en, fr` in `security.txt` denotes supported security-disclosure response languages rather than full site localization; bilingual `/fr/` pages tracked for Beta milestone. |
| `HELIUM-EHCA-06` | P3 | `.well-known/mta-sts.txt:2`, `brand/index.html:122-146` | `mta-sts.txt` is in `testing` mode; unversioned SVGs rely on `max-age=0, must-revalidate`. | **DEFERRED** | Promoting `mta-sts.txt` to `mode: enforce` requires live Cloudflare TLS-RPT validation across mail flows; `max-age=0, must-revalidate` in `_headers:45` already prevents stale SVG caching. |

---

## 2. Post-Edit Verification Results

Executed on Windows 11 (`PowerShell 5.1`) after all final edits:

```text
> & $py scripts\verify-site.py
enhancedheuristics.ca static verification PASSED. (exit 0)

> & $py -O -m unittest discover -s tests -v
Ran 10 tests in 1.407s — OK (exit 0)
```

- **Line-Ending & Encoding Check:** `0` UTF-8 BOMs, `0` CRLF files, `0` protected-title violations, `0` unauthorized `TitanHold` hits.
- **Static Deploy Isolation:** `deploy.yml` stages strictly allowlisted web files (`index.html`, `404.html`, `brand/index.html`, `_headers`, `robots.txt`, `sitemap.xml`, `llms*.txt`, `site.webmanifest`, `.well-known/`, `assets/`) and installs `wrangler` from `package-lock.json` via `npm ci --ignore-scripts --no-audit --no-fund` in a zero-secret step.

---

## 3. Public-Visibility Readiness Rubric

| Criterion | Status | Evidence |
| :--- | :---: | :--- |
| Root governance (`README`, `LICENSE`, `NOTICE`, `SECURITY`, `CONTRIBUTING`) | **PASS** | All 5 files present at root and enforced by `scripts/verify-site.py` |
| Pure-static strict CSP (`0` inline JS/styles/`on*`, `0` Workers) | **PASS** | `verify-site.py` + `tests/test_ui_contracts.py` (`10/10` pass) |
| Cross-repo brand, feed-count & `llms*.txt` consistency | **PASS** | `23` advisory / `14` breach feeds, `GraceHopper`/`Eh-Crucible`/`Eh-FlowMatic` & `Eh-Ops` aligned |
| Supply-chain & CI workflow hardening | **PASS** | Isolated `wrangler` install (`--ignore-scripts`), `python3 -O` in `ci.yml`, `zizmor`, SHA-pinned actions |
| Org segregation & protected-title compliance | **PASS** | `0` violations enforced by `scripts/verify-site.py` |
