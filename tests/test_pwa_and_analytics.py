# -*- coding: utf-8 -*-
"""Tests for PWA manifest, Service Worker, and GA4 / Microsoft Clarity / CF Analytics hooks."""

from __future__ import annotations

import json
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from scripts.build_modern_blogger_theme import build_blogger_xml

REPO_ROOT = Path(__file__).resolve().parents[1]
FRONTEND_DIR = REPO_ROOT / "frontend"
PUBLIC_DIR = FRONTEND_DIR / "public"


def test_pwa_manifest_is_valid_arabic_rtl_json():
    manifest_path = PUBLIC_DIR / "manifest.webmanifest"
    assert manifest_path.exists()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert data["lang"] == "ar"
    assert data["dir"] == "rtl"
    assert data["display"] == "standalone"
    assert data["start_url"] == "/"
    assert data["name"]
    assert data["short_name"]


def test_service_worker_exists_and_handles_fetch_and_push():
    sw_path = PUBLIC_DIR / "sw.js"
    assert sw_path.exists()
    content = sw_path.read_text(encoding="utf-8")
    assert "addEventListener('install'" in content or 'addEventListener("install"' in content
    assert "addEventListener('activate'" in content or 'addEventListener("activate"' in content
    assert "addEventListener('fetch'" in content or 'addEventListener("fetch"' in content
    assert "addEventListener('push'" in content or 'addEventListener("push"' in content
    assert "notificationclick" in content

    node_bin = shutil.which("node")
    if node_bin:
        res = subprocess.run([node_bin, "--check", str(sw_path)], capture_output=True, text=True)
        assert res.returncode == 0, f"sw.js syntax error: {res.stderr}"


def test_frontend_index_html_links_manifest_and_registers_sw():
    index_path = FRONTEND_DIR / "index.html"
    assert index_path.exists()
    html = index_path.read_text(encoding="utf-8")
    assert 'rel="manifest"' in html
    assert "/manifest.webmanifest" in html
    assert "serviceWorker" in html
    assert "/sw.js" in html


def test_blogger_theme_supports_ga4_and_clarity_with_crawler_guard(monkeypatch):
    # Default (no env vars) -> clean XML without placeholder IDs
    monkeypatch.delenv("GA4_MEASUREMENT_ID", raising=False)
    monkeypatch.delenv("CLARITY_PROJECT_ID", raising=False)
    xml_default = build_blogger_xml()
    assert "googletagmanager.com/gtag/js" not in xml_default
    assert "clarity.ms/tag/" not in xml_default

    # Configured -> both GA4 & Clarity injected behind crawler guard and XML stays valid
    monkeypatch.setenv("GA4_MEASUREMENT_ID", "G-TEST12345")
    monkeypatch.setenv("CLARITY_PROJECT_ID", "clarity999")
    xml_analytics = build_blogger_xml()
    assert "G-TEST12345" in xml_analytics
    assert "googletagmanager.com/gtag/js" in xml_analytics
    assert "clarity999" in xml_analytics
    assert "clarity.ms/tag/" in xml_analytics
    assert "__koraIsCrawler" in xml_analytics

    # Must still be strictly valid XML
    ET.fromstring(xml_analytics)
