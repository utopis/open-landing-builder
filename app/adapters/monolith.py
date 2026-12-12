"""Reference page snapshotter backed by Y2Z/monolith CLI with built-in Python fallback.

Snapshots are stored strictly for offline layout/structure study. Never republish
another brand's copy, images, or design.
"""

from __future__ import annotations

import base64
import ipaddress
import mimetypes
import shutil
import socket
import subprocess
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

STUDY_NOTICE_BANNER = """
<div style="position:sticky;top:0;z-index:99999;background:#18181b;color:#fbbf24;border-bottom:1px solid #3f3f46;padding:10px 16px;font-family:Inter,system-ui,sans-serif;font-size:12px;display:flex;align-items:center;justify-content:space-between;">
  <span><strong>REFERENCE SNAPSHOT — STRUCTURE STUDY ONLY:</strong> Do not republish competitor copy, images, or designs. Rebuild original assets in Puck.</span>
  <span style="color:#a1a1aa;">Archived by Open Landing Builder</span>
</div>
"""


def _validate_public_url(url: str) -> str:
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https"):
        raise ValueError("Only http:// and https:// URLs are supported.")
    if not parsed.hostname:
        raise ValueError("Invalid URL hostname.")
    host = parsed.hostname.lower()
    if host in ("localhost", "127.0.0.1", "::1", "0.0.0.0"):
        raise ValueError("Localhost/loopback URLs cannot be snapshotted.")
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80))
        for info in infos:
            ip_str = info[4][0]
            ip = ipaddress.ip_address(ip_str)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                raise ValueError("Private network URLs cannot be snapshotted.")
    except socket.gaierror:
        # Allow DNS resolution error to surface cleanly during fetch
        pass
    return url.strip()


def _inject_study_banner(html: str) -> str:
    lower = html.lower()
    idx = lower.find("<body")
    if idx != -1:
        end_tag = html.find(">", idx)
        if end_tag != -1:
            return html[: end_tag + 1] + STUDY_NOTICE_BANNER + html[end_tag + 1 :]
    return STUDY_NOTICE_BANNER + html


def _snapshot_via_monolith(url: str, output_path: Path) -> tuple[str, int]:
    monolith_bin = shutil.which("monolith")
    if not monolith_bin:
        raise RuntimeError("monolith binary not installed")
    cmd = [
        monolith_bin,
        url,
        "--no-video",
        "--no-audio",
        "--no-js",
        "--timeout",
        "20",
        "-o",
        str(output_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False)
    if proc.returncode != 0 or not output_path.exists():
        raise RuntimeError(proc.stderr.strip() or f"monolith exited with {proc.returncode}")
    html = output_path.read_text(encoding="utf-8", errors="ignore")
    html = _inject_study_banner(html)
    output_path.write_text(html, encoding="utf-8")
    return "monolith-cli", output_path.stat().st_size


async def _snapshot_via_python_fallback(url: str, output_path: Path) -> tuple[str, int, str]:
    """Fetch HTML and inline CSS & up to 20 images as data URIs into a single HTML file."""
    headers = {"User-Agent": "Mozilla/5.0 (compatible; OpenLandingBuilderSnapshot/1.0)"}
    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True, headers=headers) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        # Re-validate final URL after any HTTP redirects to prevent SSRF via redirect
        _validate_public_url(str(resp.url))
        soup = BeautifulSoup(resp.text, "html.parser")

        # Strip scripts for safe offline structure study
        for tag in soup.find_all("script"):
            tag.decompose()

        title_text = soup.title.string.strip() if soup.title and soup.title.string else urlparse(url).netloc

        # Inline external stylesheets
        for link in soup.find_all("link", rel=lambda v: v and "stylesheet" in str(v).lower()):
            href = link.get("href")
            if not href:
                continue
            css_url = urljoin(str(resp.url), str(href))
            try:
                _validate_public_url(css_url)
                css_resp = await client.get(css_url, timeout=6.0)
                if css_resp.status_code == 200 and len(css_resp.content) < 400_000:
                    style_tag = soup.new_tag("style")
                    style_tag.string = css_resp.text
                    link.replace_with(style_tag)
            except Exception:
                continue

        # Inline up to 20 images as base64 data URIs
        inlined_imgs = 0
        for img in soup.find_all("img"):
            if inlined_imgs >= 20:
                break
            src = img.get("src")
            if not src or str(src).startswith("data:"):
                continue
            img_url = urljoin(str(resp.url), str(src))
            try:
                _validate_public_url(img_url)
                img_resp = await client.get(img_url, timeout=5.0)
                if img_resp.status_code == 200 and len(img_resp.content) < 350_000:
                    ctype = img_resp.headers.get("content-type", "").split(";")[0].strip()
                    if not ctype:
                        ctype = mimetypes.guess_type(img_url)[0] or "image/png"
                    b64 = base64.b64encode(img_resp.content).decode("ascii")
                    img["src"] = f"data:{ctype};base64,{b64}"
                    inlined_imgs += 1
            except Exception:
                continue

        html = _inject_study_banner(str(soup))
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(html, encoding="utf-8")
        return "python-fallback", output_path.stat().st_size, title_text


async def capture_snapshot(url: str, output_path: Path, title_override: str = "") -> dict[str, Any]:
    """Capture a reference URL into a single self-contained HTML file."""
    clean_url = _validate_public_url(url)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if shutil.which("monolith"):
        try:
            method, size_bytes = _snapshot_via_monolith(clean_url, output_path)
            soup = BeautifulSoup(output_path.read_text(encoding="utf-8", errors="ignore"), "html.parser")
            detected_title = soup.title.string.strip() if soup.title and soup.title.string else urlparse(clean_url).netloc
            return {
                "title": title_override.strip() or detected_title,
                "source_url": clean_url,
                "method": method,
                "size_bytes": size_bytes,
                "storage_path": str(output_path),
            }
        except Exception:
            pass

    method, size_bytes, detected_title = await _snapshot_via_python_fallback(clean_url, output_path)
    return {
        "title": title_override.strip() or detected_title,
        "source_url": clean_url,
        "method": method,
        "size_bytes": size_bytes,
        "storage_path": str(output_path),
    }
