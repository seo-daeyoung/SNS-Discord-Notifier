
import os
import json
import html
import feedparser
import requests
from html.parser import HTMLParser

RSS_URL = os.environ["INSTAGRAM_RSS_URL"]
WEBHOOK_URL = os.environ["INSTAGRAM_WEBHOOK_URL"]

STATE_FILE = "last_seen.json"


class ImageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)

        if tag == "img":
            for key in ("src", "data-src", "data-original"):
                value = attrs.get(key)
                if value:
                    self.images.append(value)
                    break

            srcset = attrs.get("srcset")
            if srcset and not self.images:
                self.images.append(
                    srcset.split(",")[0].strip().split()[0]
                )


def get_image(entry):
    # 1. Media content
    for media in entry.get("media_content", []):
        if media.get("url"):
            return media["url"]

    # 2. Media thumbnail
    for media in entry.get("media_thumbnail", []):
        if media.get("url"):
            return media["url"]

    # 3. RSS enclosure / links
    for media in entry.get("links", []):
        if media.get("type", "").startswith("image/"):
            return media.get("href")

    # 4. Content
    for item in entry.get("content", []):
        parser = ImageParser()
        parser.feed(item.get("value", ""))

        if parser.images:
            return html.unescape(parser.images[0])

    # 5. Summary / Description
    for field in ("summary", "description"):
        parser = ImageParser()
        parser.feed(entry.get(field, ""))

        if parser.images:
            return html.unescape(parser.images[0])

    return None


def send_notification(entry):
    title = entry.get("title", "Instagram 새 게시물")
    link = entry.get("link", "")
    image = get_image(entry)

    embed = {
        "title": title[:256],
        "url": link,
        "description": "신시아(@shinsiaa_) 계정에 새로운 게시물이 올라왔습니다.",
        "color": 0xC13584,
        "footer": {
            "text": "INSTAGRAM NOTIFICATION"
        }
    }

    if image:
        embed["image"] = {"url": image}
        print("이미지 발견:", image)
    else:
        print("이미지 없음:", title)

    response = requests.post(
        WEBHOOK_URL,
        json={"embeds": [embed]},
        timeout=20
    )

    response.raise_for_status()


def main():
    feed = feedparser.parse(RSS_URL)

    if not feed.entries:
        raise RuntimeError("RSS 피드를 불러오지 못했습니다.")

    entries = feed.entries

    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            seen = set(json.load(f).get("ids", []))

        new_entries = [
            entry for entry in entries
            if entry.get("id", entry.get("link")) not in seen
        ]

        new_entries = list(reversed(new_entries[:10]))

        for entry in new_entries:
            send_notification(entry)
            print("알림 전송:", entry.get("title"))

    else:
        print("최초 실행: 최신 게시물 기준점 설정")

    ids = [
        entry.get("id", entry.get("link"))
        for entry in entries[:50]
    ]

    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump({"ids": ids}, f, ensure_ascii=False)


if __name__ == "__main__":
    main()
