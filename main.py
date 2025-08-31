import discord
from discord import app_commands, Embed, PermissionOverwrite
from discord.ext import commands
from discord.ui import View, Button, Select
import os
import ast

# ============ CONFIG ============
TOKEN = "MTQwNDkyNjcyODI0NTIxOTU1Mg.GsmDnB.wBFiAoVz3QTKnNChNDL85hY-Kkry3yqWPn5GYU"

TICKET_CATEGORY_ID = 1406769745583280158
PING_ROLE_ID = 1156784455701237862
TICKET_LOG_CHANNEL_ID = 1265735093943668788

WELCOME_CHANNELS = {
    1123639052533497927: 1124035917045305428,
    1407361550993588306: 1408826624752877568
}
# ================================

intents = discord.Intents.default()
intents.members = True
intents.messages = True
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

counting_channel_id = None
last_count = 0
last_user = None


# --------------- ON READY ---------------
@bot.event
async def on_ready():
    await bot.change_presence(activity=discord.Game(name="Made by glitch"))
    print(f"✅ Logged in as {bot.user}")
    try:
        synced = await bot.tree.sync()
        print(f"🔗 Synced {len(synced)} commands")
    except Exception as e:
        print(f"❌ Error syncing commands: {e}")


# --------------- /hello ---------------
@bot.tree.command(name="hello", description="Say hello!")
async def hello(interaction: discord.Interaction):
    await interaction.response.send_message(f"Hello {interaction.user.mention}! 👋")


# --------------- /role_add ---------------
@bot.tree.command(name="role_add", description="Add a role to a member")
@app_commands.describe(member="Member to give the role", role="Role to add")
@app_commands.checks.has_permissions(manage_roles=True)
async def role_add(interaction: discord.Interaction, member: discord.Member, role: discord.Role):
    if not interaction.guild.me.guild_permissions.manage_roles:
        await interaction.response.send_message("❌ I don't have permission to manage roles.", ephemeral=True)
        return
    if role.position >= interaction.guild.me.top_role.position:
        await interaction.response.send_message("❌ I cannot assign that role because it's too high.", ephemeral=True)
        return
    try:
        await member.add_roles(role)
        await interaction.response.send_message(f"✅ {role.mention} added to {member.mention}")
    except Exception as e:
        await interaction.response.send_message(f"❌ Failed to add role: {e}", ephemeral=True)

@role_add.error
async def role_add_error(interaction: discord.Interaction, error):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("❌ You need Manage Roles permission to use this command.", ephemeral=True)


# --------------- WELCOME MESSAGE ---------------
@bot.event
async def on_member_join(member):
    welcome_channel_id = WELCOME_CHANNELS.get(member.guild.id)
    if welcome_channel_id:
        channel = bot.get_channel(welcome_channel_id)
        if channel:
            embed = Embed(
                title="Welcome!",
                description=f"Hello {member.mention}, welcome to **{member.guild.name}**!",
                color=discord.Color.green()
            )
            embed.set_thumbnail(url=member.avatar.url if member.avatar else member.default_avatar.url)
            await channel.send(embed=embed)


# --------------- TICKET PANEL ---------------
@bot.tree.command(name="ticket_panel", description="Create the ticket panel")
async def ticket_panel(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ You need admin permission.", ephemeral=True)
        return

    embed = Embed(
        title="Universe Smp Tickets",
        description="Select a ticket type below to open a support ticketMake sure to check [Partner Requirements (https://discord.com/channels/1123639052533497927/1404924481214091315).",
        color=discord.Color.blue()
    )

    select = Select(
        placeholder="Choose ticket type",
        options=[
            discord.SelectOption(label="🚨 Support", value="🚨 Support"),
            discord.SelectOption(label="🤝 Partners", value=" 🤝 Partners"),
            discord.SelectOption(label="📚 Custom Stories - Creation", value=" 📚 Custom Storie")
        ]
    )

    async def select_callback(select_interaction: discord.Interaction):
        ticket_type = select.values[0]
        user = select_interaction.user
        guild = select_interaction.guild
        category = guild.get_channel(TICKET_CATEGORY_ID)
        ping_role = guild.get_role(PING_ROLE_ID)
        log_channel = guild.get_channel(TICKET_LOG_CHANNEL_ID)

        channel_name = f"{ticket_type}-{user.name}".lower().replace(" ", "-")

        overwrites = {
            guild.default_role: PermissionOverwrite(read_messages=False),
            user: PermissionOverwrite(read_messages=True, send_messages=True)
        }
        if ping_role:
            overwrites[ping_role] = PermissionOverwrite(read_messages=True, send_messages=True)

        channel = await guild.create_text_channel(
            name=channel_name,
            overwrites=overwrites,
            category=category
        )

        await channel.send(f"{user.mention} opened a ticket! {ping_role.mention if ping_role else ''}")

        info_embed = Embed(
            title="🎫 Ticket Opened",
            description="Staff will contact you shortly.",
            color=discord.Color.green()
        )
        await channel.send(embed=info_embed)

        # Buttons
        claim_button = Button(label="Claim", style=discord.ButtonStyle.gray)
        close_button = Button(label="Close", style=discord.ButtonStyle.red)
        reason_button = Button(label="Close with Reason", style=discord.ButtonStyle.blurple)

        async def claim_callback(interaction_claim: discord.Interaction):
            await channel.set_permissions(interaction_claim.user, read_messages=True, send_messages=True)
            await interaction_claim.response.send_message(f"✅ {interaction_claim.user.mention} claimed this ticket.", ephemeral=True)

        async def close_callback(interaction_close: discord.Interaction):
            await interaction_close.response.send_message("✅ Closing ticket...", ephemeral=True)
            await channel.delete()

        class CloseWithReasonModal(discord.ui.Modal, title="Close Ticket with Reason"):
            reason = discord.ui.TextInput(
                label="Reason",
                placeholder="Enter reason for closing the ticket",
                style=discord.TextStyle.paragraph
            )

            async def on_submit(self, modal_interaction: discord.Interaction):
                embed = Embed(
                    title="🎟️ Ticket Closed with Reason",
                    description=(f"**Closed by:** {modal_interaction.user.mention}\n"
                                 f"**User:** {user.mention}\n"
                                 f"**Reason:** {self.reason.value}"),
                    color=discord.Color.orange()
                )
                if log_channel:
                    await log_channel.send(embed=embed)
                await modal_interaction.response.send_message("✅ Ticket closed with reason.", ephemeral=True)
                await channel.delete()

        async def reason_callback(interaction_reason: discord.Interaction):
            await interaction_reason.response.send_modal(CloseWithReasonModal())

        claim_button.callback = claim_callback
        close_button.callback = close_callback
        reason_button.callback = reason_callback

        view = View()
        view.add_item(claim_button)
        view.add_item(close_button)
        view.add_item(reason_button)

        await channel.send("Use the buttons below to manage this ticket:", view=view)
        await select_interaction.response.send_message(f"✅ Ticket created: {channel.mention}", ephemeral=True)

    select.callback = select_callback

    view = View()
    view.add_item(select)
    await interaction.response.send_message(embed=embed, view=view)



# --- TIMEOUT ---
@bot.tree.command(name="timeout", description="Timeout a member for a set duration (in minutes)")
@app_commands.describe(member="Member to timeout", minutes="How long to timeout (in minutes)", reason="Reason for timeout")
@app_commands.checks.has_permissions(moderate_members=True)
async def timeout(interaction: discord.Interaction, member: discord.Member, minutes: int, reason: str = "No reason provided"):
    duration = timedelta(minutes=minutes)
    await member.timeout(duration, reason=reason)
    await interaction.response.send_message(f"⏳ {member.mention} has been timed out for {minutes} minutes. Reason: {reason}")

# --- BAN ---
@bot.tree.command(name="ban", description="Ban a member from the server")
@app_commands.describe(member="Member to ban", reason="Reason for the ban")
@app_commands.checks.has_permissions(ban_members=True)
async def ban(interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
    await member.ban(reason=reason)
    await interaction.response.send_message(f"🔨 {member.mention} has been banned. Reason: {reason}")

# --- PURGE ---
@bot.tree.command(name="purge", description="Delete multiple messages from a channel")
@app_commands.describe(amount="Number of messages to delete")
@app_commands.checks.has_permissions(manage_messages=True)
async def purge(interaction: discord.Interaction, amount: int):
    if amount < 1 or amount > 100:
        await interaction.response.send_message("❌ You can only delete between 1 and 100 messages.", ephemeral=True)
        return
    deleted = await interaction.channel.purge(limit=amount)
    await interaction.response.send_message(f"🧹 Deleted {len(deleted)} messages.", ephemeral=True)


@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user}")
    try:
        # Sync globally
        synced = await bot.tree.sync()
        print(f"🔗 Synced {len(synced)} global commands")

        # Or: sync only to a guild for instant updates
        # guild = discord.Object(id=YOUR_GUILD_ID)
        # synced = await bot.tree.sync(guild=guild)
        # print(f"🔗 Synced {len(synced)} commands to guild {guild.id}")

    except Exception as e:
        print(f"❌ Error syncing commands: {e}")

# --------------- RUN BOT --------------- 
bot.run(TOKEN)