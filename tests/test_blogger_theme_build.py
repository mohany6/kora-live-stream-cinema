import xml.etree.ElementTree as ET
from pathlib import Path
import pytest
from scripts.build_modern_blogger_theme import generate_theme_preview, generate_blogger_xml, get_platform_url

def test_blogger_theme_valid_xml():
    xml_path = generate_blogger_xml()
    assert xml_path.exists()
    tree = ET.parse(xml_path)
    root = tree.getroot()
    assert "html" in root.tag.lower()

def test_blogger_match_links_use_path_route():
    xml_path = generate_blogger_xml()
    content = xml_path.read_text(encoding="utf-8")
    platform_url = get_platform_url()
    assert "/match/" in content
    assert "ad-slot-header" in content or "Official Sponsor" in content
    assert "ad-slot-sticky" in content or "sticky-ad" in content


def test_blogger_theme_javascript_syntax_validity():
    """Verify with Node.js that every single inline script in the Blogger theme has ZERO syntax errors."""
    import subprocess
    import shutil

    repo_root = Path(__file__).resolve().parents[1]
    generate_theme_preview()
    generate_blogger_xml()

    node_bin = shutil.which("node")
    if not node_bin:
        pytest.skip("Node.js not available for syntax check")

    check_script = repo_root / "test_theme_js_syntax.js"
    result = subprocess.run([str(node_bin), str(check_script)], cwd=str(repo_root), capture_output=True, text=True)
    assert result.returncode == 0, f"JS Syntax Errors found:\n{result.stderr}\n{result.stdout}"


def test_blogger_theme_uses_h1_for_post_title_and_supports_bing_verification(monkeypatch):
    from scripts.build_modern_blogger_theme import build_blogger_xml

    monkeypatch.setenv("BING_MSVALIDATE_TOKEN", "BING_VERIFY_12345")
    xml = build_blogger_xml()
    assert "<h1" in xml and "<data:post.title/></h1>" in xml
    assert "name='msvalidate.01'" in xml
    assert "BING_VERIFY_12345" in xml



