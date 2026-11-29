import os, json, asyncio
from datetime import datetime, timezone
from pathlib import Path
import discord
from discord.ext import commands, tasks
from mcstatus import JavaServer
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN', '').strip()
MC_ADDRESS = os.getenv('MINECRAFT_SERVER', '').strip()
REFRESH_SECONDS = int(os.getenv('REFRESH_SECONDS', '30'))
DATA_FILE = Path('status_message.json')

if not TOKEN:
    raise RuntimeError('Missing DISCORD_TOKEN in .env')
if not MC_ADDRESS:
    raise RuntimeError('Missing MINECRAFT_SERVER in .env (host:port)')

intents = discord.Intents.default()
bot = commands.Bot(command_prefix='!', intents=intents)

GREEN = 0x2F7D32
BROWN = 0x79502B

def load_target():
    if DATA_FILE.exists():
        try: return json.loads(DATA_FILE.read_text(encoding='utf-8'))
        except Exception: pass
    return None

def save_target(channel_id, message_id):
    DATA_FILE.write_text(json.dumps({'channel_id': channel_id, 'message_id': message_id}, indent=2), encoding='utf-8')

def get_mc_status():
    try:
        server = JavaServer.lookup(MC_ADDRESS)
        status = server.status()
        return {
            'online': True,
            'players': status.players.online,
            'max_players': status.players.max,
            'ping': round(status.latency),
            'version': status.version.name,
        }
    except Exception:
        return {'online': False}

def build_embed(data):
    checked = datetime.now(timezone.utc).strftime('%H:%M:%S UTC')
    embed = discord.Embed(title='🌴 NAKHLAMC NETWORK', color=GREEN if data['online'] else 0xB33A3A)
    if data['online']:
        embed.description = '🟢 **SERVER ONLINE**'
        embed.add_field(name='Players', value=f"`{data['players']}/{data['max_players']}`", inline=True)
        embed.add_field(name='Ping', value=f"`{data['ping']} ms`", inline=True)
        embed.add_field(name='Version', value=f"`{data['version']}`", inline=True)
    else:
        embed.description = '🔴 **SERVER OFFLINE**'
        embed.add_field(name='Players', value='`0/—`', inline=True)
        embed.add_field(name='Ping', value='`—`', inline=True)
        embed.add_field(name='Version', value='`—`', inline=True)
    embed.add_field(name='Server Address', value=f'`{MC_ADDRESS}`', inline=False)
    embed.set_footer(text=f'Auto-updating every {REFRESH_SECONDS}s • Last check: {checked}')
    return embed

async def update_status_message():
    target = load_target()
    if not target: return
    data = await asyncio.to_thread(get_mc_status)
    try:
        channel = bot.get_channel(int(target['channel_id'])) or await bot.fetch_channel(int(target['channel_id']))
        message = await channel.fetch_message(int(target['message_id']))
        await message.edit(embed=build_embed(data))
    except (discord.NotFound, discord.Forbidden, discord.HTTPException):
        # If the saved status message was deleted, recreate it in the configured channel.
        try:
            channel = bot.get_channel(int(target['channel_id'])) or await bot.fetch_channel(int(target['channel_id']))
            msg = await channel.send(embed=build_embed(data))
            save_target(channel.id, msg.id)
        except Exception as e:
            print(f'Unable to refresh status message: {e}')
    except Exception as e:
        print(f'Unable to refresh status message: {e}')

@tasks.loop(seconds=REFRESH_SECONDS)
async def refresher():
    await update_status_message()

@refresher.before_loop
async def before_refresher():
    await bot.wait_until_ready()
    await asyncio.sleep(3)

@bot.event
async def on_ready():
    try:
        await bot.tree.sync()
    except Exception as e:
        print('Slash command sync issue:', e)
    if not refresher.is_running():
        refresher.start()
    print(f'Logged in as {bot.user} — status updater running')

@bot.tree.command(name='setupstatus', description='Create or set the auto-refresh Minecraft status message in this channel')
@commands.guild_only()
async def setupstatus(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.manage_guild:
        await interaction.response.send_message('You need Manage Server permission to run this command.', ephemeral=True)
        return
    await interaction.response.defer(ephemeral=True)
    data = await asyncio.to_thread(get_mc_status)
    message = await interaction.channel.send(embed=build_embed(data))
    save_target(interaction.channel.id, message.id)
    await interaction.followup.send(f'Status message created. It will refresh every {REFRESH_SECONDS} seconds in this channel.', ephemeral=True)

bot.run(TOKEN)
