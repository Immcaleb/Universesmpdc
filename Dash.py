from flask import Flask, render_template, request, redirect
import discord
from discord.ext import commands
import asyncio

# Discord bot instance
intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

app = Flask(__name__)

# Example: store config in-memory
guild_configs = {}

# Home page
@app.route("/")
def home():
    return render_template("dashboard.html", guilds=guild_configs)

# Endpoint to create a webhook
@app.route("/create_webhook", methods=["POST"])
def create_webhook():
    guild_id = int(request.form.get("guild_id"))
    channel_id = int(request.form.get("channel_id"))
    channel = bot.get_channel(channel_id)
    if channel:
        async def do_webhook():
            await channel.create_webhook(name="AutoWebhook")
        asyncio.run(do_webhook())
    return redirect("/")

# Endpoint to assign auto role
@app.route("/set_auto_role", methods=["POST"])
def set_auto_role():
    guild_id = int(request.form.get("guild_id"))
    role_id = int(request.form.get("role_id"))
    guild_configs[guild_id] = {"auto_role": role_id}
    return redirect("/")

# Run Flask + Bot
def run_app():
    app.run(host="0.0.0.0", port=5000)

if __name__ == "__main__":
    import threading
    threading.Thread(target=run_app).start()
    bot.run("YOUR_BOT_TOKEN")