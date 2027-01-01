<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/EnhancedHeuristics/.github/main/brand/wordmark-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/EnhancedHeuristics/.github/main/brand/wordmark-light.svg">
    <img alt="Enhanced Heuristics" src="https://raw.githubusercontent.com/EnhancedHeuristics/.github/main/brand/wordmark-dark.svg" width="380">
  </picture>
</div>

# EnhancedHeuristics.ca

Pure-static, strict-CSP organization website and project directory for **[enhancedheuristics.ca](https://enhancedheuristics.ca)** (`https://enhancedheuristics.com/` redirects `301` -> `.ca`), hosted on Cloudflare Pages (`$0/month` Free tier, zero Workers, zero tracking cookies, zero inline scripts).

## Repository Layout

| Path | Purpose |
| :--- | :--- |
| [`index.html`](index.html) | Organization homepage, Eh & EyeEh project directory, JSON-LD metadata |
| [`brand/index.html`](brand/index.html) | Visual identity, Arctic Heuristic color swatches, canonical SVGs, and handbooks |
| [`404.html`](404.html) | Strict-CSP static error page (`noindex`) |
| [`_headers`](_headers) | Cloudflare Pages security headers (`default-src 'none'`, `style-src 'self'`, `script-src-attr 'none'`, HSTS preload, COOP/COEP/CORP) |
| [`assets/`](assets/) | Self-hosted `Space Grotesk` WOFF2 (`OFL-SpaceGrotesk.txt`), SHA-256-versioned `style.css`, canonical SVGs, and `og-card.png` |
| [`.well-known/`](.well-known/) | RFC 9116 [`security.txt`](.well-known/security.txt) and [`mta-sts.txt`](.well-known/mta-sts.txt) |
| [`llms.txt`](llms.txt), [`llms-full.txt`](llms-full.txt) | Machine-readable directory summaries |
| [`robots.txt`](robots.txt), [`sitemap.xml`](sitemap.xml), [`site.webmanifest`](site.webmanifest) | Crawler, sitemap, and PWA webmanifest metadata |
| [`scripts/verify-site.py`](scripts/verify-site.py) | Offline static CSP, JSON-LD, asset hash, BOM/CRLF, and protected-title verifier |
| [`tests/`](tests/) | Offline `unittest` suite (`test_verify_site.py`, `test_ui_contracts.py`) |
| [`SECURITY.md`](SECURITY.md), [`CONTRIBUTING.md`](CONTRIBUTING.md) | Coordinated disclosure policy and contributor checklist |

## Security & CSP Architecture

- **Pure-Static Allowlist Staging:** [`.github/workflows/deploy.yml`](.github/workflows/deploy.yml) stages strictly allowlisted web files into `${RUNNER_TEMP}/eh-pages-dist` (never deploying `.git/`, `README.md`, `scripts/`, or `tests/`).
- **Zero Executable Inline Scripts:** Only `type="application/ld+json"` metadata is embedded in `index.html`.
- **Self-Hosted Assets Only:** Zero external Google Fonts, analytics scripts, or third-party CDNs.

## Local Preview & Verification

```powershell
# Windows PowerShell 5.1
$py = 'C:\Users\andre\AppData\Roaming\uv\python\cpython-3.13.18-windows-x86_64-none\python.exe'
& $py scripts\verify-site.py; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $py -O -m unittest discover -s tests -v; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $py -m http.server 8787
```

```bash
# Linux / macOS
python3 scripts/verify-site.py
python3 -O -m unittest discover -s tests -v
python3 -m http.server 8787
```

## Security & Contributing

- **Security Advisories:** See [`SECURITY.md`](SECURITY.md) or email [`security@enhancedheuristics.ca`](mailto:security@enhancedheuristics.ca) ([`/.well-known/security.txt`](.well-known/security.txt)).
- **Contributing:** See [`CONTRIBUTING.md`](CONTRIBUTING.md).

## License

Apache License 2.0 — Copyright 2026-2027 Andrew D. Paolucci / EnhancedHeuristics.ca. See [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).
