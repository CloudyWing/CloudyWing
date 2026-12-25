"""以筆記站 RSS 的最新文章更新 README.md 的文章清單，清單有變動時隨機更換橫幅髮型。"""

import random
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

FEED_URL = "https://cloudywing.net/feed.xml"
POST_COUNT = 5
START = "<!-- POSTS:START -->"
END = "<!-- POSTS:END -->"
ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
BANNER_PATTERN = re.compile(r"\(assets/banner/([\w-]+)\.svg\)")


def fetch_posts(url):
    request = urllib.request.Request(url, headers={"User-Agent": "profile-readme-updater"})
    with urllib.request.urlopen(request, timeout=30) as response:
        root = ET.fromstring(response.read())

    posts = []
    for item in root.iterfind("./channel/item"):
        title = " ".join((item.findtext("title") or "").split())
        link = (item.findtext("link") or "").strip()
        published = item.findtext("pubDate")
        if title and published and re.fullmatch(r"https://cloudywing\.net/[^\s<>]*", link):
            posts.append((parsedate_to_datetime(published), title, link))

    # RSS 依更新時間排序，清單需要的是發布日順序；同日文章以連結排序，避免編輯舊文使清單換序。
    posts.sort(key=lambda post: (post[0], post[2]), reverse=True)
    return posts[:POST_COUNT]


def render(posts):
    lines = []
    for published, title, link in posts:
        escaped = re.sub(r"([\\`*_\[\]<>&~$])", r"\\\1", title)
        lines.append(f"- {published:%Y-%m-%d} [{escaped}](<{link}>)")
    return "\n".join(lines)


def change_banner(text):
    match = BANNER_PATTERN.search(text)
    if match is None:
        sys.exit("README.md 找不到橫幅圖片。")

    choices = sorted(path.stem for path in (ROOT / "assets/banner").glob("*.svg") if path.stem != match[1])
    if not choices:
        return text

    selected = random.choice(choices)
    print(f"橫幅由 {match[1]} 換成 {selected}。")
    return BANNER_PATTERN.sub(f"(assets/banner/{selected}.svg)", text, count=1)


def main():
    posts = fetch_posts(sys.argv[1] if len(sys.argv) > 1 else FEED_URL)
    if len(posts) < POST_COUNT:
        sys.exit(f"RSS 只有 {len(posts)} 篇有效文章，README 維持不變。")

    text = README.read_text(encoding="utf-8")
    if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
        sys.exit("README.md 的文章標記缺少、重複或順序錯誤。")

    head, rest = text.split(START)
    tail = rest.split(END)[1]
    updated = f"{head}{START}\n\n{render(posts)}\n\n{END}{tail}"
    if updated == text:
        print("文章清單沒有變動。")
        return

    README.write_text(change_banner(updated), encoding="utf-8", newline="\n")
    print("文章清單已更新。")


if __name__ == "__main__":
    main()
