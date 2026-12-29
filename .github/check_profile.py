"""Check README references without fetching arbitrary URLs from pull requests."""

from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]


class References(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = set()

    def handle_starttag(self, tag, attrs):
        if tag in ("img", "a"):
            key = "src" if tag == "img" else "href"
            self.targets.add(dict(attrs)[key])


def check(target):
    url = urlsplit(target)
    if url.scheme == "https" and url.hostname:
        return
    if url.scheme == "mailto" and "@" in url.path:
        return
    if target.startswith("#"):
        return
    if url.scheme or url.netloc or url.path.startswith("/"):
        raise ValueError(f"Use HTTPS or a repository-relative path: {target}")

    path = (ROOT / unquote(url.path)).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        raise ValueError(f"Missing file or path outside repository: {target}")
    if path.suffix == ".svg":
        svg = ElementTree.parse(path).getroot()
        if svg.tag != "{http://www.w3.org/2000/svg}svg" or not svg.get("viewBox"):
            raise ValueError(f"Invalid SVG or missing viewBox: {target}")


if __name__ == "__main__":
    source = (ROOT / "README.md").read_text(encoding="utf-8")
    refs = References()
    refs.feed(source)
    # Markdown links and images, including an image nested in a link.
    refs.targets.update(re.findall(r"\]\(([^\s)]+)\)", source))
    for target in sorted(refs.targets):
        check(target)
    print(f"Checked {len(refs.targets)} distinct references.")
