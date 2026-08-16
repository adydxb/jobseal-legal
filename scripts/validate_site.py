from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
errors: list[str] = []


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self.in_title = False
        self.links: list[tuple[str, str]] = []
        self.has_viewport = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "title":
            self.in_title = True
        if tag == "meta" and values.get("name") == "viewport":
            self.has_viewport = True
        for attribute in ("href", "src"):
            value = values.get(attribute)
            if value:
                self.links.append((attribute, value))

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title += data


html_files = sorted(ROOT.rglob("*.html"))
if not html_files:
    errors.append("No HTML pages found")

for page in html_files:
    parser = PageParser()
    parser.feed(page.read_text(encoding="utf-8"))
    if not parser.title.strip():
        errors.append(f"Missing title: {page.relative_to(ROOT)}")
    if not parser.has_viewport:
        errors.append(f"Missing viewport: {page.relative_to(ROOT)}")

    for attribute, target in parser.links:
        if target.startswith(("mailto:", "tel:", "#")):
            continue
        parsed = urlparse(target)
        if parsed.scheme in {"http", "https"}:
            if parsed.scheme != "https":
                errors.append(f"Insecure external link in {page.relative_to(ROOT)}: {target}")
            continue
        if parsed.scheme:
            continue

        clean_path = parsed.path
        if not clean_path:
            continue
        if clean_path.startswith("/jobseal-legal/"):
            clean_path = clean_path[len("/jobseal-legal/"):]
        elif clean_path.startswith("/"):
            clean_path = clean_path[1:]
        else:
            candidate = (page.parent / clean_path).resolve()
            if candidate.is_dir():
                candidate /= "index.html"
            if not candidate.exists():
                errors.append(
                    f"Broken {attribute} in {page.relative_to(ROOT)}: {target}"
                )
            continue

        candidate = ROOT / clean_path
        if candidate.is_dir() or clean_path.endswith("/"):
            candidate /= "index.html"
        if not candidate.exists():
            errors.append(f"Broken {attribute} in {page.relative_to(ROOT)}: {target}")

manifest_path = ROOT / "site.webmanifest"
try:
    json.loads(manifest_path.read_text(encoding="utf-8"))
except (OSError, json.JSONDecodeError) as exc:
    errors.append(f"Invalid web manifest: {exc}")

for image_path, expected_size in {
    ROOT / "assets" / "jobseal-icon.png": (1024, 1024),
    ROOT / "assets" / "og.png": (1200, 630),
}.items():
    try:
        with Image.open(image_path) as image:
            image.verify()
        with Image.open(image_path) as image:
            if image.size != expected_size:
                errors.append(
                    f"Wrong image dimensions for {image_path.name}: {image.size}"
                )
    except OSError as exc:
        errors.append(f"Invalid image {image_path.name}: {exc}")

required_text = {
    ROOT / "privacy" / "index.html": [
        "Retention and deletion",
        "Third-party services and SDKs",
        "Information handled by the app",
    ],
    ROOT / "terms" / "index.html": [
        "Standard End User License Agreement",
        "Pricing and subscriptions",
        "cancellation",
    ],
    ROOT / "support" / "index.html": [
        "JobSeal Support",
        "Never include client names",
    ],
}
for path, phrases in required_text.items():
    content = path.read_text(encoding="utf-8")
    for phrase in phrases:
        if phrase not in content:
            errors.append(f"Missing required content in {path.relative_to(ROOT)}: {phrase}")

if errors:
    raise SystemExit("Site validation failed:\n- " + "\n- ".join(errors))

print(f"Validated {len(html_files)} HTML pages, internal links, manifest, images, and required legal sections.")
