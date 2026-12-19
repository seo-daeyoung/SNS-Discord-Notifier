import os
import re
import discord
import feedparser
import requests

TOKEN = os.environ["DISCORD_BOT_TOKEN"]
CHANNEL_ID = int(os.environ["DISCORD_CHANNEL_ID"])
RSS_URL = os.environ["INSTAGRAM_RSS_URL"]

intents = discord.Intents.default()
intents.message_content = True

client = discord.Client(intents=intents)


def get_instagram_post(url):
    feed = feedparser.parse(RSS_URL)

    for entry in feed.entries:
        if url.rstrip("/") in entry.get("link", "").rstrip("/"):
            image = None

            for media in entry.get("media_content", []):
                image = media.get("url")
                if image:
                    break

            if not image:
                for media in entry.get("media_thumbnail", []):
                    image = media.get("url")
                    if image:
                        break

            return entry.get("title", "Instagram 게시물"), image

    return "Instagram 게시물", None


@client.event
async def on_ready():
    print(f"로그인 성공: {client.user}")


@client.event
async def on_message(message):
    if message.author.bot:
        return

    if message.channel.id != CHANNEL_ID:
        return

    urls = re.findall(
        r"https?://(?:www\.)?instagram\.com/(?:p|reel|tv)/[^\s]+",
        message.content
    )

    if not urls:
        return

    for url in urls:
        title, image = get_instagram_post(url)

        embed = discord.Embed(
            title=title[:256],
            url=url,
            description="Instagram 게시물",
            color=0xC13584
        )

        if image:
            embed.set_image(url=image)

        embed.set_footer(text="INSTAGRAM NOTIFICATION")

        await message.channel.send(embed=embed)

    await message.delete()


client.run(TOKEN)
