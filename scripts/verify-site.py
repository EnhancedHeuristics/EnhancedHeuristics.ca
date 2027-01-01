#!/usr/bin/env python3
"""Static site, JSON-LD, CSP, and link verification for enhancedheuristics.ca."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import parse_qs, urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FILES = [
    "index.html",
    "404.html",
    "brand/index.html",
    "site.webmanifest",
    "assets/css/style.css",
    "assets/img/mark.svg",
    "assets/img/mark-dark.svg",
    "assets/img/mark-light.svg",
    "assets/img/wordmark-dark.svg",
    "assets/img/wordmark-light.svg",
    "assets/img/pillar-eh.svg",
    "assets/img/pillar-eyeeh.svg",
    "assets/img/eh-core.svg",
    "assets/img/eh-ops.svg",
    "assets/img/eh-synology.svg",
    "assets/img/eh-level.svg",
    "assets/img/eh-unifi.svg",
    "assets/img/og-card.png",
    "assets/img/favicon.svg",
    "assets/fonts/space-grotesk-latin-wght.woff2",
    "assets/fonts/OFL-SpaceGrotesk.txt",
    "_headers",
    "robots.txt",
    "sitemap.xml",
    "llms.txt",
    "llms-full.txt",
    "LICENSE",
    "NOTICE",
    "SECURITY.md",
    "CONTRIBUTING.md",
    ".gitattributes",
    ".well-known/security.txt",
    ".well-known/mta-sts.txt",
]

FORBIDDEN_PATHS = ["_worker.js", "wrangler.toml", "wrangler.jsonc", "wrangler.json", "functions"]

PAOLUCCI_NEAR_ENG_RE = re.compile(
    r"(?:paolucci.{0,180}\bengineers?\b|\bengineers?\b.{0,180}paolucci)",
    re.IGNORECASE | re.DOTALL,
)
TITANHOLD_RE = re.compile(r"titanhold", re.IGNORECASE)
EXPIRES_RE = re.compile(r"^Expires:\s*(.+)$", re.MULTILINE)


def _asset_sha8(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8]


class _HtmlAuditor(HTMLParser):
    def __init__(self, html_name: str, root: Path, errors: list[str]) -> None:
        super().__init__(convert_charrefs=False)
        self._html_name = html_name
        self._root = root
        self._errors = errors
        self._in_script = False
        self._is_json_ld = False
        self._buf: list[str] = []
        self.stylesheets: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        attr_map = {k.lower(): v for k, v in attrs}
        for k, v in attrs:
            kl = k.lower()
            if kl == "style":
                self._errors.append(f"{self._html_name}: inline style attribute on <{tag_l}> forbidden")
            elif kl.startswith("on") and len(kl) > 2:
                self._errors.append(f"{self._html_name}: inline event handler {kl} forbidden")
            if kl in ("href", "src") and v:
                v_stripped = v.strip()
                if v_stripped.lower().startswith(("javascript:", "data:", "vbscript:")):
                    self._errors.append(f"{self._html_name}: unsafe URI {v!r}")
                elif v_stripped.startswith("/assets/") and "?" in v_stripped:
                    parts = urlsplit(v_stripped)
                    v_tags = parse_qs(parts.query).get("v")
                    if v_tags:
                        asset_path = self._root / parts.path.lstrip("/")
                        if not asset_path.is_file():
                            self._errors.append(f"{self._html_name}: versioned asset missing on disk: {parts.path}")
                        else:
                            expected = _asset_sha8(asset_path)
                            if v_tags[0] != expected:
                                self._errors.append(
                                    f"{self._html_name}: stale cache-busting tag on {v_stripped} "
                                    f"(expected ?v={expected})"
                                )
        if tag_l == "link":
            rel_tokens = (attr_map.get("rel") or "").lower().split()
            if "stylesheet" in rel_tokens and attr_map.get("href"):
                self.stylesheets.append(attr_map["href"].strip())
        if tag_l == "script":
            self._in_script = True
            self._buf = []
            norm = [(k.lower(), (v or "").strip().lower()) for k, v in attrs]
            if norm == [("type", "application/ld+json")]:
                self._is_json_ld = True
            else:
                self._is_json_ld = False
                self._errors.append(f"{self._html_name}: executable <script> tag not allowed")

    def handle_data(self, data: str) -> None:
        if self._in_script and self._is_json_ld:
            self._buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "script":
            if self._is_json_ld:
                try:
                    parsed = json.loads("".join(self._buf).strip())
                    if not isinstance(parsed, dict) or "@context" not in parsed:
                        self._errors.append(f"{self._html_name}: JSON-LD missing @context")
                except json.JSONDecodeError as exc:
                    self._errors.append(f"{self._html_name}: invalid JSON-LD: {exc}")
            self._in_script = False
            self._is_json_ld = False
            self._buf = []


def verify(root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    for rel in REQUIRED_FILES:
        p = root / rel
        if not p.is_file() or p.stat().st_size == 0:
            errors.append(f"Missing or empty required file: {rel}")

    for forbidden in FORBIDDEN_PATHS:
        if (root / forbidden).exists():
            errors.append(f"Forbidden Workers/Functions path present: {forbidden}")

    text_exts = {".html", ".css", ".txt", ".xml", ".md", ".svg", ".yml", ".yaml", ".py", ".json"}
    for path in root.rglob("*"):
        if ".git" in path.parts or not path.is_file():
            continue
        if path.suffix.lower() in text_exts or path.name == "_headers":
            raw = path.read_bytes()
            if raw.startswith(b"\xef\xbb\xbf"):
                errors.append(f"{path.relative_to(root)}: UTF-8 BOM detected")
            if b"\r\n" in raw:
                errors.append(f"{path.relative_to(root)}: CRLF detected")
            txt = raw.decode("utf-8")
            rel = path.relative_to(root).as_posix()
            if PAOLUCCI_NEAR_ENG_RE.search(txt) and rel != "scripts/verify-site.py":
                errors.append(f"{rel}: protected title restriction violated")
            if TITANHOLD_RE.search(txt) and rel not in {"scripts/verify-site.py", "docs/MULTI_FRONTIER_AUDIT_2027-01-01.md"}:
                errors.append(f"{rel}: cross-org TitanHold reference forbidden")

    lic_path = root / "LICENSE"
    if lic_path.is_file() and len(lic_path.read_text(encoding="utf-8").splitlines()) < 100:
        errors.append("LICENSE appears truncated (expected full Apache-2.0 text)")

    css_path = root / "assets" / "css" / "style.css"
    expected_css_href = f"/assets/css/style.css?v={_asset_sha8(css_path)}" if css_path.is_file() else None
    for html_name in ("index.html", "404.html", "brand/index.html"):
        hp = root / html_name
        if hp.is_file():
            auditor = _HtmlAuditor(html_name, root, errors)
            auditor.feed(hp.read_text(encoding="utf-8"))
            auditor.close()
            if expected_css_href and expected_css_href not in auditor.stylesheets:
                errors.append(
                    f"{html_name}: stylesheet link must match {expected_css_href} (found {auditor.stylesheets!r})"
                )

    sec_path = root / ".well-known" / "security.txt"
    if sec_path.is_file():
        sec_txt = sec_path.read_text(encoding="utf-8")
        if "Contact: mailto:security@enhancedheuristics.ca" not in sec_txt:
            errors.append(".well-known/security.txt missing security@enhancedheuristics.ca")
        if "Canonical: https://enhancedheuristics.ca/.well-known/security.txt" not in sec_txt:
            errors.append(".well-known/security.txt missing Canonical URL")
        m = EXPIRES_RE.search(sec_txt)
        if not m:
            errors.append(".well-known/security.txt missing Expires")
        else:
            dt = datetime.fromisoformat(m.group(1).strip().replace("Z", "+00:00"))
            if dt <= datetime.now(timezone.utc):
                errors.append(".well-known/security.txt Expires is in the past")

    sm_path = root / "sitemap.xml"
    if sm_path.is_file():
        tree = ET.parse(sm_path).getroot()
        locs = [(n.text or "").strip() for n in tree.iter() if n.tag.endswith("}loc") or n.tag == "loc"]
        if not locs or any(not loc.startswith("https://enhancedheuristics.ca/") for loc in locs):
            errors.append("sitemap.xml contains invalid or non-canonical URLs")

    return errors


def main() -> int:
    errs = verify()
    if errs:
        for e in errs:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    print("enhancedheuristics.ca static verification PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
