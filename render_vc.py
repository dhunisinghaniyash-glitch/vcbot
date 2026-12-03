import asyncio
import os

import discord
from aiohttp import web
from discord.ext import tasks

# These come from Render's "Environment" settings, not from this file.
TOKEN = os.environ["DISCORD_TOKEN"]
VOICE_CHANNEL_ID = int(os.environ["VOICE_CHANNEL_ID"])

client = discord.Client()


async def handle_ping(request):
    return web.Response(text="OK")


async def start_web_server():
    """Tiny web page so cron-job.org has something to visit."""
    app = web.Application()
    app.router.add_get("/", handle_ping)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 10000))
    await web.TCPSite(runner, "0.0.0.0", port).start()
    print(f"Web server running on port {port}")


@tasks.loop(seconds=60)
async def keep_connected():
    channel = client.get_channel(VOICE_CHANNEL_ID)
    if channel is None:
        print("Can't find that voice channel. Check the ID and that this account is in the server.")
        return

    vc = channel.guild.voice_client
    try:
        if vc is None or not vc.is_connected():
            if vc is not None:
                await vc.disconnect(force=True)
            await channel.connect(reconnect=True)
            print(f"Connected to {channel.name}")
        elif vc.channel.id != channel.id:
            await vc.move_to(channel)
    except Exception as e:
        print(f"Could not connect, will retry: {e}")


@client.event
async def on_ready():
    print(f"Logged in as {client.user}")
    if not keep_connected.is_running():
        keep_connected.start()


async def main():
    await start_web_server()
    await client.start(TOKEN)


asyncio.run(main())
