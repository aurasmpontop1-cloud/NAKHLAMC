NAKHLAMC STATUS BOT — AUTO REFRESH

Requirements: Python 3.10+

1) Install Python.
2) Copy .env.example and rename it to .env
3) Edit .env and add:
   - DISCORD_TOKEN: your Discord bot token
   - MINECRAFT_SERVER: your Java server host:port
4) Open terminal in this folder and run:
   pip install -r requirements.txt
   python bot.py
5) Invite the bot to your Discord server with these permissions:
   - View Channels
   - Send Messages
   - Embed Links
   - Read Message History
   Application Commands (OAuth2 scope)
6) In the channel where you want the status embed, run:
   /setupstatus

The bot creates one status embed and edits that same message every 30 seconds.
It remembers the message/channel IDs in status_message.json. If the message is deleted,
it recreates the status post in the saved channel.


SECURITY:
Keep .env private. Never share your bot token. If exposed, regenerate it in the Discord Developer Portal.
