import os
import json
import re
import html
import feedparser
import requests

RSS_URL = os.environ["INSTAGRAM_RSS_URL"]
WEBHOOK_URL = os.environ["INSTAGRAM_WEBHOOK_URL"]

STATE_FILE = "last_seen.json"


def get_image(entry):
    for media in entry.get("media_content", []):
        if media.get("url"):
            return media["url"]

    for media in entry.get("media_thumbnail", []):
        if media.get("url"):
            return media["url"]

    content = entry.get("summary", "")
    match = re.search(r'<img[^>]+src=["\']([^"\']+)', content)

    return match.group(1) if match else None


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
        with open(STATE_FILE, "r") as f:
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

    with open(STATE_FILE, "w") as f:
        json.dump({"ids": ids}, f)


if __name__ == "__main__":
    main()
