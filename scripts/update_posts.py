"""Refresh the "Latest writing" list in README.md from the blog's RSS feed."""
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import quote, urlsplit

BLOG = "https://denis-blog.vercel.app"
README = Path(__file__).resolve().parent.parent / "README.md"
COUNT = 3


def render(feed: bytes) -> str:
    posts = []
    for item in ET.fromstring(feed).iter("item"):
        title = " ".join(item.findtext("title", "").split())
        # The feed links to an older domain with a double slash, so keep only the path.
        path = re.sub(r"/+", "/", urlsplit(item.findtext("link", "").strip()).path)
        date = parsedate_to_datetime(item.findtext("pubDate", ""))
        if title and path.startswith("/blog/"):
            posts.append((date, re.sub(r"([\\\[\]<>*_`])", r"\\\1", title), quote(path)))
    if not posts:
        sys.exit("The feed has no posts; README.md was not changed.")
    posts.sort(reverse=True)
    return "\n".join(f"- [{t}]({BLOG}{p}) · {d:%b %Y}" for d, t, p in posts[:COUNT])


def main() -> None:
    if len(sys.argv) > 1:
        feed = Path(sys.argv[1]).read_bytes()
    else:
        with urllib.request.urlopen(f"{BLOG}/feed.xml", timeout=30) as response:
            feed = response.read()
    block = f"<!-- posts:start -->\n{render(feed)}\n<!-- posts:end -->"
    text, found = re.subn(
        r"<!-- posts:start -->.*?<!-- posts:end -->",
        lambda _: block,
        README.read_text(encoding="utf-8"),
        flags=re.S,
    )
    if found != 1:
        sys.exit("README.md must contain one posts:start / posts:end pair.")
    README.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
