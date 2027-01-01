# Contributing to EnhancedHeuristics.ca

Thank you for contributing to **EnhancedHeuristics.ca** (`https://enhancedheuristics.ca`), the pure-static organization hub for **Enhanced Heuristics**.

## Repository Standards

1. **64-Character SHA-256 Git Object Format:** Configure `git config core.autocrlf false` on Windows. All text files must be BOM-free UTF-8 with Unix LF (`\n`) line endings.
2. **Zero-Worker Pure-Static CSP:**
   - Never introduce `_worker.js`, `functions/`, `wrangler.*`, executable `<script>` tags, inline `style="..."` attributes, `<style>` blocks, or `on*=` event handlers.
   - Only `type="application/ld+json"` structured metadata is permitted in `index.html`.
   - Maintain strict `_headers` security policies (`default-src 'none'`, `style-src 'self'`, `script-src-attr 'none'`, HSTS preload, COOP/COEP/CORP).
3. **Cache-Busting Hash Parity:** When updating `assets/css/style.css` or versioned SVGs, update the matching `?v=<sha8>` query parameter across `index.html`, `brand/index.html`, and `404.html`.
4. **Protected Title & Segregation Compliance:** Follow the [Organization Branding Guide](https://github.com/EnhancedHeuristics/.github/blob/main/docs/BRANDING_GUIDE.md) and [Development Guide](https://github.com/EnhancedHeuristics/.github/blob/main/docs/DEVELOPMENT_GUIDE.md).
5. **Security Disclosures:** Follow [`SECURITY.md`](SECURITY.md) (`security@enhancedheuristics.ca`).

## Local Verification (Zero Third-Party Dependencies)

```powershell
# Windows PowerShell 5.1
& 'C:\Users\andre\AppData\Roaming\uv\python\cpython-3.13.18-windows-x86_64-none\python.exe' scripts\verify-site.py; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& 'C:\Users\andre\AppData\Roaming\uv\python\cpython-3.13.18-windows-x86_64-none\python.exe' -O -m unittest discover -s tests -v; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
```

```bash
# Linux / macOS
python3 scripts/verify-site.py
python3 -O -m unittest discover -s tests -v
```
