import discord
from discord.ext import commands
from discord import app_commands
import json
import random
import asyncio
from datetime import datetime, timedelta, timezone
import io
import os
from dotenv import load_dotenv

load_dotenv()

# Bot setup
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix='/', intents=intents)

# Server restriction
ALLOWED_SERVER_ID = 1405521672349679687
SERVER_INVITE_LINK = 'https://discord.gg/MsjT6v9anC'

# Channel IDs
DEPOSIT_CATEGORY = 1433161677498749030
WITHDRAW_CATEGORY = 1433161627963756655
TRANSCRIPT_CHANNEL = 1372558760245202964
LOG_CHANNEL = 1382699316166131852
DEPOSIT_LOG_CHANNEL = 1433436466763272222
WITHDRAW_LOG_CHANNEL = 1433436488150028449

# Data storage
DATA_FILE = 'bank_data.json'
CONFIG_FILE = 'config.json'
ROBLOX_FILE = 'roblox.json'
INVITE_FILE = 'invite.json'
MEMBER_HISTORY_FILE = 'member_history.json'
INTEREST_FILE = 'interest.json'

# Global game state storage
active_mines = {}
active_towers = {}
active_duels = {}
active_tickets = {}  # Track active tickets per user
invite_cache = {}  # Cache guild invites
invite_reward_cooldown = {
}  # Track last reward time per user to prevent duplicates
pending_invite_rewards = {
}  # Track who invited whom (member_id: inviter_id) - rewards pending role assignment
chat_participants = set()  # Track users who have chatted since last roll
chat_reward_panel_message = None  # Store the panel message for updates
next_chat_reward_time = None  # Track when next reward rolls
chat_rewards_enabled = True  # Track if chat rewards are enabled

# Max bet limit
MAX_BET = 5000000000  # 5B
MIN_BET = 10000000  # 10M

# Invite rewards settings
INVITE_REWARD_ROLE = 1433159602836602921
INVITE_REWARD_CHANNEL = 1433162316190318672
INVITE_REWARD_AMOUNT = 52000000  # 101M gems (for both inviter and invited member)

# Chat rewards settings
CHAT_REWARD_CHANNELS = [1432793596188164286,
                        1384169468342698157]  # Channels where messages count
CHAT_REWARD_PANEL_CHANNEL = 1433745564138475530  # Channel to send the panel
CHAT_REWARD_WINNERS_CHANNEL = 1436025822413717704  # Channel to send winners announcement
CHAT_REWARD_AMOUNT = 50000000  # 50M gems
CHAT_REWARD_WINNERS = 4  # Number of winners per roll
CHAT_REWARD_INTERVAL = 14400  # 4 hours in seconds
CHAT_REWARD_FILE = 'chat_rewards.json'

# Admin role
ADMIN_ROLE_ID = 1361408266042871869

# Interest roles by wagered amount
INTEREST_ROLES = {
    0: {
        'role_id': None,
        'rate': 0.05
    },  # No role for 0
    5000000000: {
        'role_id': 1361312747220107404,
        'rate': 0.08
    },  # 5B+
    10000000000: {
        'role_id': 1361312746272063558,
        'rate': 0.12
    },  # 10B+
    25000000000: {
        'role_id': 1361312745349451796,
        'rate': 0.20
    },  # 25B+
    100000000000: {
        'role_id': 1361312744422506597,
        'rate': 0.35
    },  # 100B+
    250000000000: {
        'role_id': 1361312743352828085,
        'rate': 0.60
    },  # 250B+
    500000000000: {
        'role_id': 1361312742283280576,
        'rate': 0.90
    },  # 500B+
    1000000000000: {
        'role_id': 1361312738072068176,
        'rate': 1.10
    },  # 1T
    2500000000000: {
        'role_id': 1361312738940293271,
        'rate': 1.30
    },  # 2.5T
    5000000000000: {
        'role_id': 1361312737237663867,
        'rate': 1.50
    }  # 5T
}

# Bank balance roles
BALANCE_ROLES = {
    0: 1361312754358554825,  # Starter role 0+
    150000000: 1361312753398321252,  # 150M+
    800000000: 1361312752022454454,  # 800M+
    1600000000: 1361312751409954999,  # 1.6B+
    4000000000: 1361312750172635237,  # 4B+
    10000000000: 1361312748822331487,  # 10B+
    25000000000: 1361312748109303968  # 25B+
}


def load_data():
    try:
        with open(DATA_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        default_data = {}
        save_data(default_data)
        return default_data


def save_data(data):
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, indent=4)


def load_roblox():
    try:
        with open(ROBLOX_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        default_data = {}
        save_roblox(default_data)
        return default_data


def save_roblox(data):
    with open(ROBLOX_FILE, 'w') as f:
        json.dump(data, f, indent=4)


def load_invites():
    try:
        with open(INVITE_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        default_data = {}
        save_invites(default_data)
        return default_data


def save_invites(data):
    with open(INVITE_FILE, 'w') as f:
        json.dump(data, f, indent=4)


def load_member_history():
    try:
        with open(MEMBER_HISTORY_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        default_data = {}
        save_member_history(default_data)
        return default_data


def save_member_history(data):
    with open(MEMBER_HISTORY_FILE, 'w') as f:
        json.dump(data, f, indent=4)


def load_interest_data():
    try:
        with open(INTEREST_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        default_data = {
            'last_payout_time': None,
            'next_payout_time': None
        }
        save_interest_data(default_data)
        return default_data


def save_interest_data(data):
    with open(INTEREST_FILE, 'w') as f:
        json.dump(data, f, indent=4)


def load_chat_rewards():
    try:
        with open(CHAT_REWARD_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        default_data = {
            'next_roll_time': None,
            'last_winners': [],
            'enabled': True,
            'panel_message_id': None,
            'panel_channel_id': None
        }
        save_chat_rewards(default_data)
        return default_data


def save_chat_rewards(data):
    with open(CHAT_REWARD_FILE, 'w') as f:
        json.dump(data, f, indent=4)


def load_config():
    try:
        with open(CONFIG_FILE, 'r') as f:
            config_data = json.load(f)
            # Ensure disabled_games exists in config
            if 'disabled_games' not in config_data:
                config_data['disabled_games'] = []
            # Ensure invite_rewards_enabled exists in config
            if 'invite_rewards_enabled' not in config_data:
                config_data['invite_rewards_enabled'] = True
            # Ensure mines config exists
            if 'mines_min' not in config_data:
                config_data['mines_min'] = 1
            if 'mines_max' not in config_data:
                config_data['mines_max'] = 24
            save_config(config_data)
            return config_data
    except FileNotFoundError:
        default_config = {
            'cf_win_chance': 42.0, 
            'daily_interest': 0.5, 
            'disabled_games': [], 
            'invite_rewards_enabled': True,
            'mines_min': 1,
            'mines_max': 24
        }
        save_config(default_config)
        return default_config


def save_config(config):
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=4)


bank_data = load_data()
config = load_config()
roblox_data = load_roblox()
invite_data = load_invites()
member_history = load_member_history()
interest_data = load_interest_data()
chat_rewards_data = load_chat_rewards()
chat_rewards_enabled = chat_rewards_data.get('enabled', True)


def parse_amount(amount_str):
    if isinstance(amount_str, int):
        return amount_str

    amount_str = str(amount_str).lower().replace(',', '').strip()

    multipliers = {'k': 1000, 'm': 1000000, 'b': 1000000000}

    for suffix, multiplier in multipliers.items():
        if amount_str.endswith(suffix):
            try:
                number = float(amount_str[:-1])
                return int(number * multiplier)
            except ValueError:
                return None

    try:
        return int(float(amount_str))
    except ValueError:
        return None


def is_game_disabled(game_name):
    """Check if a game is currently disabled"""
    disabled_games = config.get('disabled_games', [])
    return game_name.lower() in [g.lower() for g in disabled_games]


def get_user_data(user_id):
    user_id = str(user_id)
    if user_id not in bank_data:
        bank_data[user_id] = {
            'balance': 0,
            'total_wagered': 0,
            'last_interest': None,
            'total_deposited': 0,
            'total_withdrawn': 0
        }
        save_data(bank_data)
    return bank_data[user_id]


def get_roblox_username(user_id):
    user_id = str(user_id)
    return roblox_data.get(user_id)


def set_roblox_username(user_id, username):
    user_id = str(user_id)
    roblox_data[user_id] = username
    save_roblox(roblox_data)


async def update_balance(user_id, amount, guild=None, member=None):
    user_id = str(user_id)
    user_data = get_user_data(user_id)
    user_data['balance'] += amount
    save_data(bank_data)

    # Update balance role immediately if we have guild/member context
    if guild and member:
        await update_balance_role(member, user_data['balance'])

    return user_data['balance']


async def increment_wagered(user_id, amount, guild, member):
    """Increment wagered amount and update interest role"""
    user_id = str(user_id)
    user_data = get_user_data(user_id)
    user_data['total_wagered'] += amount
    save_data(bank_data)

    # Update interest role immediately based on new wagered amount
    await update_interest_role(member, user_data['total_wagered'])

    return user_data['total_wagered']


def calculate_interest(user_id):
    user_data = get_user_data(user_id)
    wagered = user_data['total_wagered']

    # Find the highest tier the user qualifies for
    applicable_tier = 0
    for threshold in sorted(INTEREST_ROLES.keys(), reverse=True):
        if wagered >= threshold:
            applicable_tier = threshold
            break

    return INTEREST_ROLES[applicable_tier]['rate']


def get_interest_role_for_wagered(wagered):
    """Get the appropriate interest role based on wagered amount"""
    applicable_tier = 0
    for threshold in sorted(INTEREST_ROLES.keys(), reverse=True):
        if wagered >= threshold:
            applicable_tier = threshold
            break
    return INTEREST_ROLES[applicable_tier]['role_id']


def get_balance_role_for_amount(balance):
    """Get the appropriate balance role based on balance amount"""
    applicable_tier = 0
    for threshold in sorted(BALANCE_ROLES.keys(), reverse=True):
        if balance >= threshold:
            applicable_tier = threshold
            break
    return BALANCE_ROLES[applicable_tier]


async def update_interest_role(member, wagered):
    """Update a user's interest role based on their wagered amount"""
    try:
        target_role_id = get_interest_role_for_wagered(wagered)

        # Get all interest role IDs (excluding None)
        all_interest_role_ids = {
            info['role_id']
            for info in INTEREST_ROLES.values() if info['role_id'] is not None
        }

        # Check if user already has the correct role
        current_interest_roles = [
            role for role in member.roles if role.id in all_interest_role_ids
        ]

        # If user already has the target role and no other interest roles, no update needed
        if target_role_id:
            if len(current_interest_roles) == 1 and current_interest_roles[0].id == target_role_id:
                return True
        else:
            # Target is None (lowest tier), if user has no interest roles, no update needed
            if len(current_interest_roles) == 0:
                return True

        # Remove all old interest roles
        if current_interest_roles:
            await member.remove_roles(*current_interest_roles,
                                      reason='Interest tier update')

        # Add new interest role if applicable
        if target_role_id:
            new_role = member.guild.get_role(target_role_id)
            if new_role:
                await member.add_roles(new_role,
                                       reason='Interest tier achieved')

        return True
    except Exception as e:
        print(f'❌ Error updating interest role for {member.name}: {e}')
        return False


async def update_balance_role(member, balance):
    """Update a user's balance role based on their balance"""
    try:
        target_role_id = get_balance_role_for_amount(balance)

        # Get all balance role IDs
        all_balance_role_ids = set(BALANCE_ROLES.values())

        # Check current balance roles
        current_balance_roles = [
            role for role in member.roles if role.id in all_balance_role_ids
        ]

        # If user already has the correct role and no other balance roles, no update needed
        if len(current_balance_roles) == 1 and current_balance_roles[0].id == target_role_id:
            return True

        # Remove all old balance roles
        if current_balance_roles:
            await member.remove_roles(*current_balance_roles,
                                      reason='Balance tier update')

        # Add new balance role
        new_role = member.guild.get_role(target_role_id)
        if new_role:
            await member.add_roles(new_role, reason='Balance tier achieved')

        return True
    except Exception as e:
        print(f'❌ Error updating balance role for {member.name}: {e}')
        return False


def format_gems(amount):
    return f'{int(amount):,}'


async def check_server(interaction: discord.Interaction) -> bool:
    if interaction.guild_id != ALLOWED_SERVER_ID:
        embed = discord.Embed(
            title='Wrong Server! ❌',
            description=
            f'This bot is exclusive to our **main server:**\n\n**JOIN HERE:** {SERVER_INVITE_LINK}',
            color=0xED4245,
            timestamp=datetime.utcnow())
        embed.set_footer(text='This bot only works in the official server')
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return False
    return True


def has_active_withdraw_ticket(user_id):
    """Check if user has an active withdraw ticket"""
    user_id = str(user_id)
    return user_id in active_tickets and 'withdraw' in active_tickets[user_id]


def is_admin(user: discord.Member) -> bool:
    """Check if user has admin permissions or admin role"""
    if user.guild_permissions.administrator:
        return True
    return any(role.id == ADMIN_ROLE_ID for role in user.roles)


async def log_game(guild, user, game_type, bet, result, profit, new_balance):
    try:
        log_channel = guild.get_channel(LOG_CHANNEL)
        if not log_channel:
            return

        color = 0x57F287 if profit >= 0 else 0xED4245

        embed = discord.Embed(title=f'🎮 {game_type} Game',
                              color=color,
                              timestamp=datetime.utcnow())
        embed.add_field(name='Player', value=user.mention, inline=True)
        embed.add_field(name='Result', value=result, inline=True)
        embed.add_field(name='Bet',
                        value=f'{format_gems(bet)} gems',
                        inline=True)
        embed.add_field(
            name='Profit/Loss',
            value=f'{"+" if profit >= 0 else ""}{format_gems(profit)} gems',
            inline=True)
        embed.add_field(name='New Balance',
                        value=f'{format_gems(new_balance)} gems',
                        inline=True)
        embed.set_footer(text=f'{user.name}', icon_url=user.display_avatar.url)

        await log_channel.send(embed=embed)
    except:
        pass


async def log_admin_action(guild,
                           admin,
                           action_type,
                           target_user=None,
                           details=None):
    try:
        log_channel = guild.get_channel(LOG_CHANNEL)
        if not log_channel:
            return

        embed = discord.Embed(title=f'⚙️ Admin Action: {action_type}',
                              color=0x5865F2,
                              timestamp=datetime.utcnow())
        embed.add_field(name='Admin', value=admin.mention, inline=True)

        if target_user:
            embed.add_field(name='Target User',
                            value=target_user.mention,
                            inline=True)

        if details:
            for key, value in details.items():
                embed.add_field(name=key, value=value, inline=True)

        embed.set_footer(text=f'Admin: {admin.name}',
                         icon_url=admin.display_avatar.url)

        await log_channel.send(embed=embed)
    except:
        pass


class DepositModal(discord.ui.Modal, title='💎 Deposit Gems'):
    roblox_username = discord.ui.TextInput(
        label='What is your Roblox username?',
        placeholder='Enter your Roblox username',
        required=True,
        max_length=50)

    amount = discord.ui.TextInput(label='How much are you depositing?',
                                  placeholder='e.g., 1000, 1m, 5b',
                                  required=True,
                                  max_length=20)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()

        set_roblox_username(interaction.user.id, self.roblox_username.value)

        parsed_amount = parse_amount(self.amount.value)

        embed = discord.Embed(title='📥 Deposit Request',
                              color=0x5865F2,
                              timestamp=datetime.utcnow())
        embed.add_field(name='Discord User',
                        value=interaction.user.mention,
                        inline=True)
        embed.add_field(name='Roblox Username',
                        value=self.roblox_username.value,
                        inline=True)
        embed.add_field(
            name='Amount',
            value=f'{self.amount.value}' +
            (f' ({format_gems(parsed_amount)} gems)' if parsed_amount else ''),
            inline=False)
        embed.add_field(name='Status',
                        value='⏳ Pending Staff Review',
                        inline=False)
        embed.set_footer(text=f'User ID: {interaction.user.id}')

        await interaction.followup.send(embed=embed)


class WithdrawModal(discord.ui.Modal, title='💎 Withdraw Gems'):
    roblox_username = discord.ui.TextInput(
        label='What is your Roblox username?',
        placeholder='Enter your Roblox username',
        required=True,
        max_length=50)

    amount = discord.ui.TextInput(label='How much are you withdrawing?',
                                  placeholder='e.g., 1000, 1m, 5b',
                                  required=True,
                                  max_length=20)

    async def on_submit(self, interaction: discord.Interaction):
        user_data = get_user_data(interaction.user.id)
        parsed_amount = parse_amount(self.amount.value)

        if parsed_amount is None or parsed_amount <= 0:
            await interaction.response.send_message('❌ Invalid amount!',
                                                    ephemeral=True)
            return

        if user_data['balance'] < parsed_amount:
            await interaction.response.send_message(
                f'❌ Insufficient balance! You have {format_gems(user_data["balance"])} gems.',
                ephemeral=True)
            return

        await interaction.response.defer()

        set_roblox_username(interaction.user.id, self.roblox_username.value)

        await update_balance(interaction.user.id, -parsed_amount,
                             interaction.guild, interaction.user)
        user_data = get_user_data(interaction.user.id)
        new_balance = user_data['balance']

        embed = discord.Embed(title='📤 Withdraw Request',
                              color=0xED4245,
                              timestamp=datetime.utcnow())
        embed.add_field(name='Discord User',
                        value=interaction.user.mention,
                        inline=True)
        embed.add_field(name='Roblox Username',
                        value=self.roblox_username.value,
                        inline=True)
        embed.add_field(name='Amount',
                        value=f'{format_gems(parsed_amount)} gems',
                        inline=False)
        embed.add_field(
            name='Balance Removed',
            value=f'✅ {format_gems(parsed_amount)} gems removed from balance',
            inline=False)
        embed.add_field(name='New Balance',
                        value=f'{format_gems(new_balance)} gems',
                        inline=False)
        embed.add_field(name='Status',
                        value='⏳ Pending Staff Review',
                        inline=False)
        embed.set_footer(text=f'User ID: {interaction.user.id}')

        complete_button = discord.ui.Button(
            label='Completed',
            style=discord.ButtonStyle.success,
            custom_id=f'withdraw_complete_{interaction.user.id}_{parsed_amount}'
        )

        async def complete_callback(button_interaction: discord.Interaction):
            if not is_admin(button_interaction.user):
                await button_interaction.response.send_message(
                    '❌ Only admins can complete withdrawals!', ephemeral=True)
                return

            user_data_check = get_user_data(interaction.user.id)
            user_data_check['total_withdrawn'] = user_data_check.get(
                'total_withdrawn', 0) + parsed_amount
            save_data(bank_data)

            log_channel = button_interaction.guild.get_channel(
                WITHDRAW_LOG_CHANNEL)
            if log_channel:
                log_embed = discord.Embed(
                    title='New Withdraw',
                    description=
                    f'{interaction.user.mention} just claimed **{format_gems(parsed_amount)} gems** to their mailbox! 💎',
                    color=0x5865F2)
                log_embed.set_footer(text='Enjoy your gems!')
                await log_channel.send(embed=log_embed)

            user_id = str(interaction.user.id)
            if user_id in active_tickets and 'withdraw' in active_tickets[
                    user_id]:
                del active_tickets[user_id]['withdraw']
                if not active_tickets[user_id]:
                    del active_tickets[user_id]

            await button_interaction.response.send_message(
                '✅ Withdrawal logged! Ticket will close in 15 seconds...',
                ephemeral=True)

            await asyncio.sleep(15)

            if button_interaction.channel:
                await button_interaction.channel.delete()

        complete_button.callback = complete_callback

        view = discord.ui.View(timeout=None)
        view.add_item(complete_button)

        await interaction.followup.send(embed=embed, view=view)


class BankView(discord.ui.View):

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label='💎 Balance',
                       style=discord.ButtonStyle.primary,
                       custom_id='balance_btn')
    async def balance_button(self, interaction: discord.Interaction,
                             button: discord.ui.Button):
        user_data = get_user_data(interaction.user.id)
        interest_rate = calculate_interest(interaction.user.id)
        roblox_username = get_roblox_username(interaction.user.id)

        embed = discord.Embed(title=f"{interaction.user.name}'s Balance",
                              color=0x5865F2,
                              timestamp=datetime.utcnow())
        embed.set_thumbnail(url=interaction.user.display_avatar.url)

        embed.add_field(
            name='💎 Deposited',
            value=f'{format_gems(user_data.get("total_deposited", 0))}',
            inline=True)
        embed.add_field(
            name='📤 Withdrawn',
            value=f'{format_gems(user_data.get("total_withdrawn", 0))}',
            inline=True)
        embed.add_field(name='🎲 Wagered',
                        value=f'{format_gems(user_data["total_wagered"])}',
                        inline=True)

        embed.add_field(name='Balance',
                        value=f'```{format_gems(user_data["balance"])}```',
                        inline=False)

        if roblox_username:
            embed.set_footer(
                text=
                f'Roblox: {roblox_username} | Interest: {interest_rate}% daily'
            )
        else:
            embed.set_footer(
                text=
                f'Interest: {interest_rate}% daily | Use /roblox to set username'
            )

        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label='📥 Deposit',
                       style=discord.ButtonStyle.green,
                       custom_id='deposit_btn')
    async def deposit_button(self, interaction: discord.Interaction,
                             button: discord.ui.Button):
        user_id = str(interaction.user.id)

        # Check if user already has a deposit ticket
        if user_id in active_tickets and 'deposit' in active_tickets[user_id]:
            await interaction.response.send_message(
                '❌ You already have an active deposit ticket!', ephemeral=True)
            return

        embed = discord.Embed(
            title='📥 Open Deposit Ticket?',
            description=
            'Click **Confirm** to create a deposit ticket.\n\nA private channel will be created for you.',
            color=0x57F287,
            timestamp=datetime.utcnow())
        embed.set_footer(text='This will expire in 60 seconds')
        view = ConfirmView(interaction.user, 'deposit')
        await interaction.response.send_message(embed=embed,
                                                view=view,
                                                ephemeral=True)

    @discord.ui.button(label='📤 Withdraw',
                       style=discord.ButtonStyle.red,
                       custom_id='withdraw_btn')
    async def withdraw_button(self, interaction: discord.Interaction,
                              button: discord.ui.Button):
        user_id = str(interaction.user.id)

        # Check if user already has a withdraw ticket
        if user_id in active_tickets and 'withdraw' in active_tickets[user_id]:
            await interaction.response.send_message(
                '❌ You already have an active withdraw ticket!',
                ephemeral=True)
            return

        embed = discord.Embed(
            title='📤 Open Withdraw Ticket?',
            description=
            'Click **Confirm** to create a withdraw ticket.\n\nA private channel will be created for you.',
            color=0xED4245,
            timestamp=datetime.utcnow())
        embed.set_footer(text='This will expire in 60 seconds')
        view = ConfirmView(interaction.user, 'withdraw')
        await interaction.response.send_message(embed=embed,
                                                view=view,
                                                ephemeral=True)


class ConfirmView(discord.ui.View):

    def __init__(self, user, ticket_type):
        super().__init__(timeout=60)
        self.user = user
        self.ticket_type = ticket_type

    @discord.ui.button(label='✅ Confirm', style=discord.ButtonStyle.green)
    async def yes_button(self, interaction: discord.Interaction,
                         button: discord.ui.Button):
        if interaction.user.id != self.user.id:
            await interaction.response.send_message(
                '❌ This is not your confirmation!', ephemeral=True)
            return

        guild = interaction.guild
        user_id = str(interaction.user.id)

        if self.ticket_type == 'deposit':
            # Check again before creating
            if user_id in active_tickets and 'deposit' in active_tickets[
                    user_id]:
                await interaction.response.send_message(
                    '❌ You already have an active deposit ticket!',
                    ephemeral=True)
                return

            category = guild.get_channel(DEPOSIT_CATEGORY)
            ticket_name = f'deposit-{interaction.user.name}'.lower().replace(
                ' ', '-')
            overwrites = {
                guild.default_role:
                discord.PermissionOverwrite(read_messages=False),
                interaction.user:
                discord.PermissionOverwrite(read_messages=True,
                                            send_messages=True)
            }
            channel = await category.create_text_channel(name=ticket_name,
                                                         overwrites=overwrites)

            # Track the ticket
            if user_id not in active_tickets:
                active_tickets[user_id] = {}
            active_tickets[user_id]['deposit'] = channel.id

            ticket_embed = discord.Embed(title='🎫 Support Ticket',
                                         color=0x5865F2)
            ticket_embed.add_field(name='Ticket Creator:',
                                   value=interaction.user.mention,
                                   inline=False)
            ticket_embed.add_field(name='Ticket ID:',
                                   value=f'#{channel.id}',
                                   inline=False)
            ticket_embed.add_field(name='Issue Description:',
                                   value='Deposit Request',
                                   inline=False)
            ticket_embed.set_footer(
                text=
                f'Ticket opened by {interaction.user.name} • {datetime.utcnow().strftime("%d/%m/%Y %H:%M")}'
            )

            notice_embed = discord.Embed(
                title='⚠️ Important Notice',
                description=
                '**DO NOT ping staff members unnecessarily.**\n\nPlease wait patiently for a staff member to assist you. This may take some time depending on staff availability.',
                color=0xFEE75C)

            controls_embed = discord.Embed(
                title='🎛️ Ticket Controls',
                description=
                '**Staff:** Use the buttons below to manage this ticket.',
                color=0x5865F2)

            deposit_info = discord.Embed(
                title='📥 Deposit Information',
                description=
                f'Please fill out the form below to submit your deposit request.\n\nSend your gems in Pet Simulator 99 to:\n```idekatpitsnouse```',
                color=0x57F287)

            view = TicketControlView(channel, interaction.user.id, 'deposit')
            await channel.send(
                content=interaction.user.mention,
                embeds=[ticket_embed, notice_embed, controls_embed],
                view=view)

            deposit_button = discord.ui.Button(label='📝 Fill Deposit Form',
                                               style=discord.ButtonStyle.green)

            async def deposit_form_callback(
                    btn_interaction: discord.Interaction):
                if btn_interaction.user.id != interaction.user.id:
                    await btn_interaction.response.send_message(
                        '❌ Not your ticket!', ephemeral=True)
                    return
                await btn_interaction.response.send_modal(DepositModal())

            deposit_button.callback = deposit_form_callback
            deposit_view = discord.ui.View(timeout=None)
            deposit_view.add_item(deposit_button)

            await channel.send(embed=deposit_info, view=deposit_view)

            success_embed = discord.Embed(
                title='✅ Ticket Created',
                description=
                f'Your deposit ticket has been created!\n\n{channel.mention}',
                color=0x57F287)
            await interaction.response.edit_message(embed=success_embed,
                                                    view=None)

        else:
            # Check again before creating
            if user_id in active_tickets and 'withdraw' in active_tickets[
                    user_id]:
                await interaction.response.send_message(
                    '❌ You already have an active withdraw ticket!',
                    ephemeral=True)
                return

            user_data = get_user_data(interaction.user.id)

            if user_data['balance'] <= 0:
                error_embed = discord.Embed(
                    title='❌ No Balance',
                    description='You have no gems to withdraw!',
                    color=0xED4245)
                await interaction.response.edit_message(embed=error_embed,
                                                        view=None)
                return

            category = guild.get_channel(WITHDRAW_CATEGORY)
            ticket_name = f'withdraw-{interaction.user.name}'.lower().replace(
                ' ', '-')
            overwrites = {
                guild.default_role:
                discord.PermissionOverwrite(read_messages=False),
                interaction.user:
                discord.PermissionOverwrite(read_messages=True,
                                            send_messages=True)
            }
            channel = await category.create_text_channel(name=ticket_name,
                                                         overwrites=overwrites)

            # Track the ticket
            if user_id not in active_tickets:
                active_tickets[user_id] = {}
            active_tickets[user_id]['withdraw'] = channel.id

            ticket_embed = discord.Embed(title='🎫 Support Ticket',
                                         color=0x5865F2)
            ticket_embed.add_field(name='Ticket Creator:',
                                   value=interaction.user.mention,
                                   inline=False)
            ticket_embed.add_field(name='Ticket ID:',
                                   value=f'#{channel.id}',
                                   inline=False)
            ticket_embed.add_field(name='Issue Description:',
                                   value='Withdraw Request',
                                   inline=False)
            ticket_embed.set_footer(
                text=
                f'Ticket opened by {interaction.user.name} • {datetime.utcnow().strftime("%d/%m/%Y %H:%M")}'
            )

            notice_embed = discord.Embed(
                title='⚠️ Important Notice',
                description=
                '**DO NOT ping staff members unnecessarily.**\n\nPlease wait patiently for a staff member to assist you. This may take some time depending on staff availability.',
                color=0xFEE75C)

            controls_embed = discord.Embed(
                title='🎛️ Ticket Controls',
                description=
                '**Staff:** Use the buttons below to manage this ticket.',
                color=0x5865F2)

            withdraw_info = discord.Embed(
                title='📤 Withdraw Information',
                description=
                f'Please fill out the form below to submit your withdraw request.\n\n**Your Balance:** {format_gems(user_data["balance"])} gems',
                color=0xED4245)

            view = TicketControlView(channel, interaction.user.id, 'withdraw')
            await channel.send(
                content=interaction.user.mention,
                embeds=[ticket_embed, notice_embed, controls_embed],
                view=view)

            withdraw_button = discord.ui.Button(label='📝 Fill Withdraw Form',
                                                style=discord.ButtonStyle.red)

            async def withdraw_form_callback(
                    btn_interaction: discord.Interaction):
                if btn_interaction.user.id != interaction.user.id:
                    await btn_interaction.response.send_message(
                        '❌ Not your ticket!', ephemeral=True)
                    return
                await btn_interaction.response.send_modal(WithdrawModal())

            withdraw_button.callback = withdraw_form_callback
            withdraw_view = discord.ui.View(timeout=None)
            withdraw_view.add_item(withdraw_button)

            await channel.send(embed=withdraw_info, view=withdraw_view)

            success_embed = discord.Embed(
                title='✅ Ticket Created',
                description=
                f'Your withdraw ticket has been created!\n\n{channel.mention}',
                color=0x57F287)
            await interaction.response.edit_message(embed=success_embed,
                                                    view=None)

    @discord.ui.button(label='❌ Cancel', style=discord.ButtonStyle.grey)
    async def no_button(self, interaction: discord.Interaction,
                        button: discord.ui.Button):
        if interaction.user.id != self.user.id:
            await interaction.response.send_message(
                '❌ This is not your confirmation!', ephemeral=True)
            return

        cancel_embed = discord.Embed(title='❌ Cancelled',
                                     description='Ticket creation cancelled.',
                                     color=0x5865F2)
        await interaction.response.edit_message(embed=cancel_embed, view=None)


class TicketControlView(discord.ui.View):

    def __init__(self, channel, user_id, ticket_type):
        super().__init__(timeout=None)
        self.channel = channel
        self.user_id = user_id
        self.ticket_type = ticket_type

    @discord.ui.button(label='🔒 Close Ticket',
                       style=discord.ButtonStyle.red,
                       custom_id='close_ticket_btn')
    async def close_button(self, interaction: discord.Interaction,
                           button: discord.ui.Button):
        if not interaction.user.guild_permissions.manage_channels:
            await interaction.response.send_message(
                '❌ You need manage channels permission!', ephemeral=True)
            return

        await interaction.response.send_message(
            '🔒 Closing ticket and saving transcript...', ephemeral=True)

        transcript_channel = interaction.guild.get_channel(TRANSCRIPT_CHANNEL)
        if transcript_channel:
            messages = []
            async for message in self.channel.history(limit=100,
                                                      oldest_first=True):
                timestamp = message.created_at.strftime('%d/%m/%Y %H:%M:%S')
                messages.append(
                    f'[{timestamp}] {message.author}: {message.content}')

            transcript_text = '\n'.join(messages)
            file = discord.File(io.BytesIO(transcript_text.encode()),
                                filename=f'transcript-{self.channel.name}.txt')

            embed = discord.Embed(
                title='📄 Ticket Transcript',
                description=
                f'**Channel:** {self.channel.name}\n**Closed by:** {interaction.user.mention}',
                color=0x5865F2,
                timestamp=datetime.utcnow())

            await transcript_channel.send(embed=embed, file=file)

        # Remove from active tickets
        user_id = str(self.user_id)
        if user_id in active_tickets and self.ticket_type in active_tickets[
                user_id]:
            del active_tickets[user_id][self.ticket_type]
            if not active_tickets[user_id]:
                del active_tickets[user_id]

        await self.channel.delete()


@bot.tree.command(name='roblox', description='🎮 Set your Roblox username')
@app_commands.describe(username='Your Roblox username')
async def roblox(interaction: discord.Interaction, username: str):
    if not await check_server(interaction):
        return

    set_roblox_username(interaction.user.id, username)

    embed = discord.Embed(
        title='✅ Roblox Username Set',
        description=f'Your Roblox username has been set to: **{username}**',
        color=0x57F287,
        timestamp=datetime.utcnow())
    embed.set_footer(text=f'{interaction.user.name}',
                     icon_url=interaction.user.display_avatar.url)

    await interaction.response.send_message(embed=embed, ephemeral=True)


@bot.tree.command(name='setroblox',
                  description='🎮 [ADMIN] Set another user\'s Roblox username')
@app_commands.describe(user='User to set Roblox username for',
                       username='Roblox username')
async def setroblox(interaction: discord.Interaction, user: discord.Member,
                    username: str):
    if not await check_server(interaction):
        return

    if not is_admin(interaction.user):
        await interaction.response.send_message(
            '❌ Need administrator permissions!', ephemeral=True)
        return

    set_roblox_username(user.id, username)

    embed = discord.Embed(
        title='✅ Roblox Username Set',
        description=f'Set {user.mention}\'s Roblox username to: **{username}**',
        color=0x57F287,
        timestamp=datetime.utcnow())
    embed.add_field(name='User', value=user.mention, inline=True)
    embed.add_field(name='Roblox Username', value=username, inline=True)
    embed.set_thumbnail(url=user.display_avatar.url)
    embed.set_footer(text=f'By {interaction.user.name}',
                     icon_url=interaction.user.display_avatar.url)

    await interaction.response.send_message(embed=embed, ephemeral=True)
    await log_admin_action(interaction.guild, interaction.user,
                           'Set Roblox Username', user,
                           {'Roblox Username': username})


@bot.tree.command(name='balance', description='💎 Check your balance')
@app_commands.describe(
    hidden='Show balance publicly? (yes = public, no/default = hidden)')
@app_commands.choices(hidden=[
    app_commands.Choice(name='Yes (Public)', value='no'),
    app_commands.Choice(name='No (Hidden)', value='yes')
])
async def balance(interaction: discord.Interaction, hidden: str = 'yes'):
    if not await check_server(interaction):
        return

    user_data = get_user_data(interaction.user.id)
    interest_rate = calculate_interest(interaction.user.id)
    roblox_username = get_roblox_username(interaction.user.id)

    ephemeral = hidden == 'yes'

    embed = discord.Embed(title=f"💰 {interaction.user.name}'s Balance",
                          color=0x5865F2,
                          timestamp=datetime.utcnow())
    embed.set_thumbnail(url=interaction.user.display_avatar.url)

    embed.add_field(name='💎 Current Balance',
                    value=f'```{format_gems(user_data["balance"])} gems```',
                    inline=False)

    embed.add_field(
        name='📥 Total Deposited',
        value=f'{format_gems(user_data.get("total_deposited", 0))} gems',
        inline=True)
    embed.add_field(
        name='📤 Total Withdrawn',
        value=f'{format_gems(user_data.get("total_withdrawn", 0))} gems',
        inline=True)
    embed.add_field(name='🎲 Total Wagered',
                    value=f'{format_gems(user_data["total_wagered"])} gems',
                    inline=True)

    embed.add_field(name='📊 Daily Interest Rate',
                    value=f'{interest_rate}%',
                    inline=True)

    if roblox_username:
        embed.add_field(name='🎮 Roblox Username',
                        value=roblox_username,
                        inline=True)
    else:
        embed.add_field(name='🎮 Roblox Username',
                        value='*Not set - use /roblox*',
                        inline=True)

    await interaction.response.send_message(embed=embed, ephemeral=ephemeral)


@bot.tree.command(name='adminbalance',
                  description='💎 [ADMIN] Check any user\'s balance')
@app_commands.describe(user='User to check balance')
async def adminbalance(interaction: discord.Interaction, user: discord.Member):
    if not await check_server(interaction):
        return

    if not is_admin(interaction.user):
        await interaction.response.send_message(
            '❌ Need administrator permissions!', ephemeral=True)
        return

    user_data = get_user_data(user.id)
    interest_rate = calculate_interest(user.id)
    roblox_username = get_roblox_username(user.id)

    embed = discord.Embed(title=f"💰 {user.name}'s Balance (Admin View)",
                          color=0xED4245,
                          timestamp=datetime.utcnow())
    embed.set_thumbnail(url=user.display_avatar.url)

    embed.add_field(name='💎 Current Balance',
                    value=f'```{format_gems(user_data["balance"])} gems```',
                    inline=False)

    embed.add_field(
        name='📥 Total Deposited',
        value=f'{format_gems(user_data.get("total_deposited", 0))} gems',
        inline=True)
    embed.add_field(
        name='📤 Total Withdrawn',
        value=f'{format_gems(user_data.get("total_withdrawn", 0))} gems',
        inline=True)
    embed.add_field(name='🎲 Total Wagered',
                    value=f'{format_gems(user_data["total_wagered"])} gems',
                    inline=True)

    embed.add_field(name='📊 Daily Interest Rate',
                    value=f'{interest_rate}%',
                    inline=True)

    if roblox_username:
        embed.add_field(name='🎮 Roblox Username',
                        value=roblox_username,
                        inline=True)
    else:
        embed.add_field(name='🎮 Roblox Username',
                        value='*Not set*',
                        inline=True)

    embed.add_field(name='🆔 User ID', value=f'`{user.id}`', inline=False)

    embed.set_footer(text=f'Requested by {interaction.user.name}',
                     icon_url=interaction.user.display_avatar.url)

    await interaction.response.send_message(embed=embed, ephemeral=True)


@bot.tree.command(name='getroblox',
                  description='🎮 [ADMIN] Get a user\'s Roblox username')
@app_commands.describe(user='User to check')
async def getroblox(interaction: discord.Interaction, user: discord.Member):
    if not await check_server(interaction):
        return

    if not is_admin(interaction.user):
        await interaction.response.send_message(
            '❌ Need administrator permissions!', ephemeral=True)
        return

    roblox_username = get_roblox_username(user.id)

    embed = discord.Embed(title='🎮 Roblox Username Lookup',
                          color=0x5865F2,
                          timestamp=datetime.utcnow())
    embed.add_field(name='Discord User', value=user.mention, inline=True)

    if roblox_username:
        embed.add_field(name='Roblox Username',
                        value=f'`{roblox_username}`',
                        inline=True)
    else:
        embed.add_field(name='Roblox Username', value='*Not set*', inline=True)

    embed.set_thumbnail(url=user.display_avatar.url)
    embed.set_footer(text=f'Requested by {interaction.user.name}',
                     icon_url=interaction.user.display_avatar.url)

    await interaction.response.send_message(embed=embed, ephemeral=True)


@bot.tree.command(name='coinflip', description='🪙 Flip a coin! Heads or Tails')
@app_commands.describe(choice='Choose heads (h) or tails (t)',
                       amount='Amount to bet')
async def coinflip(interaction: discord.Interaction, choice: str, amount: str):
    if not await check_server(interaction):
        return

    # Check if game is disabled
    if is_game_disabled('coinflip'):
        embed = discord.Embed(
            title='🚫 Game Temporarily Disabled',
            description='This game mode has been temporarily disabled by an administrator.\n\nPlease be patient while we work on improvements!',
            color=0xED4245,
            timestamp=datetime.utcnow())
        embed.set_footer(text='Thank you for your understanding')
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return

    if has_active_withdraw_ticket(interaction.user.id):
        await interaction.response.send_message(
            '❌ You cannot gamble while you have an active withdraw ticket!',
            ephemeral=True)
        return

    # Check if Roblox username is set
    roblox_username = get_roblox_username(interaction.user.id)
    if not roblox_username:
        await interaction.response.send_message(
            '❌ Please set your Roblox username first using `/roblox <username>`',
            ephemeral=True)
        return

    parsed_amount = parse_amount(amount)

    if parsed_amount is None or parsed_amount <= 0:
        await interaction.response.send_message('❌ Invalid amount!',
                                                ephemeral=True)
        return

    if parsed_amount < MIN_BET:
        await interaction.response.send_message(
            f'❌ Minimum bet is {format_gems(MIN_BET)} gems!', ephemeral=True)
        return

    if parsed_amount > MAX_BET:
        await interaction.response.send_message(
            f'❌ Maximum bet is {format_gems(MAX_BET)} gems!', ephemeral=True)
        return

    user_data = get_user_data(interaction.user.id)

    if user_data['balance'] < parsed_amount:
        await interaction.response.send_message(f'❌ Insufficient balance!',
                                                ephemeral=True)
        return

    choice = choice.lower()
    if choice not in ['h', 't', 'heads', 'tails']:
        await interaction.response.send_message(
            '❌ Invalid choice! Use h/heads or t/tails', ephemeral=True)
        return

    user_choice = 'Heads' if choice in ['h', 'heads'] else 'Tails'

    # Defer immediately to prevent timeout
    await interaction.response.defer()

    await increment_wagered(interaction.user.id, parsed_amount,
                            interaction.guild, interaction.user)
    await update_balance(interaction.user.id, -parsed_amount,
                         interaction.guild, interaction.user)
    save_data(bank_data)

    # Show flipping animation
    flip_embed = discord.Embed(
        title=f'🪙 Coinflip Game',
        description=
        f'**Flipping coin.**\n\n🎯 **Your Choice:** {user_choice}\n💰 **Bet Amount:** {format_gems(parsed_amount)} gems',
        color=0xFEE75C,
        timestamp=datetime.utcnow())
    flip_embed.set_author(name=interaction.user.display_name,
                          icon_url=interaction.user.display_avatar.url)
    flip_embed.set_thumbnail(
        url='https://em-content.zobj.net/source/twitter/376/coin_1fa99.png')

    await interaction.followup.send(embed=flip_embed)
    msg = await interaction.original_response()

    # Animation: Update the message 3 times
    await asyncio.sleep(1)
    flip_embed.description = f'**Flipping coin..**\n\n🎯 **Your Choice:** {user_choice}\n💰 **Bet Amount:** {format_gems(parsed_amount)} gems'
    await msg.edit(embed=flip_embed)

    await asyncio.sleep(1)
    flip_embed.description = f'**Flipping coin...**\n\n🎯 **Your Choice:** {user_choice}\n💰 **Bet Amount:** {format_gems(parsed_amount)} gems'
    await msg.edit(embed=flip_embed)

    await asyncio.sleep(1)

    win_chance = config['cf_win_chance']
    result = random.random() * 100 < win_chance

    if result:
        outcome = user_choice
        # 2x payout on win
        payout = int(parsed_amount * 2.0)
        await update_balance(interaction.user.id, payout, interaction.guild,
                             interaction.user)
        profit = payout - parsed_amount
        color = 0x57F287
        result_text = '🎉 **YOU WON!**'
        result_emoji = '✅'
    else:
        outcome = 'Tails' if user_choice == 'Heads' else 'Heads'
        profit = -parsed_amount
        color = 0xED4245
        result_text = '💔 **YOU LOST!**'
        result_emoji = '❌'

    new_balance = get_user_data(interaction.user.id)['balance']

    result_emoji = '🎉' if profit > 0 else '💔'
    embed = discord.Embed(
        title=f'🪙 Coinflip Result {result_emoji}',
        description=f'**{result_text}**\n\n🪙 The coin landed on **{outcome}**!',
        color=color,
        timestamp=datetime.utcnow())
    embed.set_author(name=interaction.user.display_name,
                     icon_url=interaction.user.display_avatar.url)

    embed.add_field(name='🎯 Your Choice',
                    value=f'**{user_choice}**',
                    inline=True)
    embed.add_field(name='🪙 Coin Result', value=f'**{outcome}**', inline=True)
    embed.add_field(name='💰 Bet Amount',
                    value=f'{format_gems(parsed_amount)} gems',
                    inline=True)

    if profit > 0:
        embed.add_field(name='✅ Profit',
                        value=f'**+{format_gems(profit)} gems**',
                        inline=True)
        embed.add_field(
            name='💎 Total Payout',
            value=f'**{format_gems(int(parsed_amount * 2.0))} gems**',
            inline=True)
    else:
        embed.add_field(name='❌ Loss',
                        value=f'**{format_gems(profit)} gems**',
                        inline=True)

    embed.set_footer(text=f'Game ID: {interaction.id}')
    embed.set_thumbnail(
        url='https://em-content.zobj.net/source/twitter/376/coin_1fa99.png')

    # Attach play again button to the result message
    view = CoinflipPlayAgainView(interaction.user.id, user_choice,
                                 parsed_amount)
    await msg.edit(embed=embed, view=view)
    await log_game(interaction.guild, interaction.user, 'Coinflip',
                   parsed_amount, 'Won' if result else 'Lost', profit,
                   new_balance)


class CoinflipPlayAgainView(discord.ui.View):

    def __init__(self, user_id, last_choice, bet_amount):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.last_choice = last_choice
        self.bet_amount = bet_amount

    @discord.ui.button(label='🔄 Play Again', style=discord.ButtonStyle.primary)
    async def play_again_button(self, interaction: discord.Interaction,
                                button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message('❌ Not your game!',
                                                    ephemeral=True)
            return

        user_data = get_user_data(self.user_id)
        if user_data['balance'] < self.bet_amount:
            await interaction.response.send_message(
                f'❌ Insufficient balance! You need {format_gems(self.bet_amount)} gems.',
                ephemeral=True)
            return

        # Defer immediately to prevent timeout
        await interaction.response.defer()

        user_data['total_wagered'] += self.bet_amount
        await update_balance(self.user_id, -self.bet_amount, interaction.guild,
                             interaction.user)
        save_data(bank_data)

        # Show flipping animation
        flip_embed = discord.Embed(
            title=f'🪙 Coinflip Game',
            description=
            f'**Flipping coin.**\n\nYou chose: **{self.last_choice}**',
            color=0xFEE75C,
            timestamp=datetime.utcnow())
        flip_embed.set_author(name=interaction.user.display_name,
                              icon_url=interaction.user.display_avatar.url)
        flip_embed.add_field(name='Bet',
                             value=f'{format_gems(self.bet_amount)} gems',
                             inline=True)

        await interaction.edit_original_response(embed=flip_embed, view=None)

        # Animation: Update the message 3 times
        await asyncio.sleep(1)
        flip_embed.description = f'**Flipping coin..**\n\nYou chose: **{self.last_choice}**'
        await interaction.edit_original_response(embed=flip_embed)

        await asyncio.sleep(1)
        flip_embed.description = f'**Flipping coin...**\n\nYou chose: **{self.last_choice}**'
        await interaction.edit_original_response(embed=flip_embed)

        await asyncio.sleep(1)

        win_chance = config['cf_win_chance']
        result = random.random() * 100 < win_chance

        if result:
            outcome = self.last_choice
            # 2x payout on win
            payout = int(self.bet_amount * 2.0)
            await update_balance(self.user_id, payout, interaction.guild,
                                 interaction.user)
            profit = payout - self.bet_amount
            color = 0x57F287
            result_text = '🎉 **YOU WON!**'
            result_emoji = '✅'
        else:
            outcome = 'Tails' if self.last_choice == 'Heads' else 'Heads'
            profit = -self.bet_amount
            color = 0xED4245
            result_text = '💔 **YOU LOST!**'
            result_emoji = '❌'

        new_balance = get_user_data(self.user_id)['balance']

        embed = discord.Embed(
            title=f'🪙 Coinflip Result',
            description=
            f'**{result_text}**\n\nThe coin landed on **{outcome}**!',
            color=color,
            timestamp=datetime.utcnow())
        embed.set_author(name=interaction.user.display_name,
                         icon_url=interaction.user.display_avatar.url)

        embed.add_field(name='🎯 Your Choice',
                        value=f'{self.last_choice}',
                        inline=True)
        embed.add_field(name='🪙 Result', value=f'{outcome}', inline=True)
        embed.add_field(name='💰 Bet',
                        value=f'{format_gems(self.bet_amount)} gems',
                        inline=True)

        if profit > 0:
            embed.add_field(name='✅ Profit',
                            value=f'+{format_gems(profit)} gems',
                            inline=True)
            embed.add_field(
                name='💎 Payout',
                value=f'{format_gems(int(self.bet_amount * 2.0))} gems',
                inline=True)
        else:
            embed.add_field(name='❌ Loss',
                            value=f'{format_gems(profit)} gems',
                            inline=True)

        embed.set_footer(text=f'Game ID: {interaction.message.id}')

        if profit > 0:
            embed.set_thumbnail(
                url=
                'https://em-content.zobj.net/source/twitter/376/coin_1fa99.png'
            )

        # Attach play again button to the result message
        view = CoinflipPlayAgainView(self.user_id, self.last_choice,
                                     self.bet_amount)
        await interaction.edit_original_response(embed=embed, view=view)
        await log_game(interaction.guild, interaction.user, 'Coinflip',
                       self.bet_amount, 'Won' if result else 'Lost', profit,
                       new_balance)


# Blackjack game state storage
active_blackjack = {}

# Card suits and values for blackjack
CARD_SUITS = {'hearts': '♥️', 'diamonds': '♦️', 'clubs': '♣️', 'spades': '♠️'}
CARD_VALUES = ['A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K']

def create_deck():
    deck = []
    for suit in CARD_SUITS.keys():
        for value in CARD_VALUES:
            deck.append({'suit': suit, 'value': value})
    random.shuffle(deck)
    return deck

def card_to_emoji(card):
    suit_emoji = CARD_SUITS[card['suit']]
    value = card['value']
    if card['suit'] in ['hearts', 'diamonds']:
        return f"**{value}{suit_emoji}**"
    else:
        return f"{value}{suit_emoji}"

def calculate_hand_value(hand):
    value = 0
    aces = 0
    for card in hand:
        if card['value'] in ['J', 'Q', 'K']:
            value += 10
        elif card['value'] == 'A':
            aces += 1
            value += 11
        else:
            value += int(card['value'])
    while value > 21 and aces > 0:
        value -= 10
        aces -= 1
    return value

def format_hand(hand, hide_second=False):
    if hide_second and len(hand) > 1:
        return f"{card_to_emoji(hand[0])}  **?**"
    return "  ".join([card_to_emoji(card) for card in hand])

@bot.tree.command(name='blackjack', description='🃏 Play Blackjack!')
@app_commands.describe(amount='Amount to bet')
async def blackjack(interaction: discord.Interaction, amount: str):
    if not await check_server(interaction):
        return
    if is_game_disabled('blackjack'):
        embed = discord.Embed(title='🚫 Game Temporarily Disabled', description='This game mode has been temporarily disabled by an administrator.\n\nPlease be patient while we work on improvements!', color=0xED4245, timestamp=datetime.utcnow())
        embed.set_footer(text='Thank you for your understanding')
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    if has_active_withdraw_ticket(interaction.user.id):
        await interaction.response.send_message('❌ You cannot gamble while you have an active withdraw ticket!', ephemeral=True)
        return
    roblox_username = get_roblox_username(interaction.user.id)
    if not roblox_username:
        await interaction.response.send_message('❌ Please set your Roblox username first using `/roblox <username>`', ephemeral=True)
        return
    parsed_amount = parse_amount(amount)
    if parsed_amount is None or parsed_amount <= 0:
        await interaction.response.send_message('❌ Invalid amount!', ephemeral=True)
        return
    if parsed_amount < MIN_BET:
        await interaction.response.send_message(f'❌ Minimum bet is {format_gems(MIN_BET)} gems!', ephemeral=True)
        return
    if parsed_amount > MAX_BET:
        await interaction.response.send_message(f'❌ Maximum bet is {format_gems(MAX_BET)} gems!', ephemeral=True)
        return
    user_data = get_user_data(interaction.user.id)
    if user_data['balance'] < parsed_amount:
        await interaction.response.send_message(f'❌ Insufficient balance!', ephemeral=True)
        return
    if interaction.user.id in active_blackjack:
        await interaction.response.send_message('❌ You already have an active blackjack game! Finish it first.', ephemeral=True)
        return
    await interaction.response.defer()
    await increment_wagered(interaction.user.id, parsed_amount, interaction.guild, interaction.user)
    await update_balance(interaction.user.id, -parsed_amount, interaction.guild, interaction.user)
    save_data(bank_data)
    deck = create_deck()
    player_hand = [deck.pop(), deck.pop()]
    dealer_hand = [deck.pop(), deck.pop()]
    player_value = calculate_hand_value(player_hand)
    dealer_value = calculate_hand_value(dealer_hand)
    game_id = f"{interaction.id}"
    active_blackjack[interaction.user.id] = {'deck': deck, 'player_hand': player_hand, 'dealer_hand': dealer_hand, 'bet': parsed_amount, 'game_id': game_id, 'doubled': False}
    if player_value == 21:
        if dealer_value == 21:
            await update_balance(interaction.user.id, parsed_amount, interaction.guild, interaction.user)
            del active_blackjack[interaction.user.id]
            embed = discord.Embed(title='Blackjack', description=f'🔗 **Game ID:** {game_id}\n\n**I ♥️ Bet |**\n{format_gems(parsed_amount)}\n\n**Your Hand**\n{format_hand(player_hand)}\n\n**Player\'s Card Value**\nValue: {player_value}\n\n**Dealer\'s Hand**\n{format_hand(dealer_hand)}\n\n**Dealer\'s Card Value**\nValue: {dealer_value}\n\n**📊 Status**\nBoth have Blackjack! Push!', color=0xFEE75C, timestamp=datetime.utcnow())
            await interaction.followup.send(embed=embed)
            await log_game(interaction.guild, interaction.user, 'Blackjack', parsed_amount, 'Push', 0, user_data['balance'])
            return
        else:
            payout = int(parsed_amount * 2.5)
            await update_balance(interaction.user.id, payout, interaction.guild, interaction.user)
            profit = payout - parsed_amount
            del active_blackjack[interaction.user.id]
            embed = discord.Embed(title='Blackjack', description=f'🎉 **Congratulations! You Won at Blackjack!** 🎉\n\n🔗 **Game ID:** {game_id}\n\n**I ♥️ Bet |**\n{format_gems(parsed_amount)}\n\n**I ♥️ Winnings |**\n{format_gems(payout)}\n\n**Your Hand**\n{format_hand(player_hand)}\n\n**Player\'s Card Value**\nValue: {player_value}\n\n**Dealer\'s Hand**\n{format_hand(dealer_hand)}\n\n**Dealer\'s Card Value**\nValue: {dealer_value}\n\n**📊 Status**\nResult: Blackjack! You win!', color=0x57F287, timestamp=datetime.utcnow())
            view = BlackjackPlayAgainView(interaction.user.id, parsed_amount)
            await interaction.followup.send(embed=embed, view=view)
            new_balance = get_user_data(interaction.user.id)['balance']
            await log_game(interaction.guild, interaction.user, 'Blackjack', parsed_amount, 'Won (Blackjack)', profit, new_balance)
            return
    embed = discord.Embed(title='Blackjack', description=f'🔗 **Game ID:** {game_id}\n\n**I ♥️ Bet |**\n{format_gems(parsed_amount)}\n\n**Your Hand**\n{format_hand(player_hand)}\n\n**Player\'s Card Value**\nValue: {player_value}\n\n**Dealer\'s Hand**\n{format_hand(dealer_hand, hide_second=True)}\n\n**📊 Status**\nYou drew {card_to_emoji(player_hand[1])}  ! Your total: {player_value}', color=0x57F287, timestamp=datetime.utcnow())
    view = BlackjackGameView(interaction.user.id)
    await interaction.followup.send(embed=embed, view=view)

class BlackjackGameView(discord.ui.View):
    def __init__(self, user_id):
        super().__init__(timeout=300)
        self.user_id = user_id
    @discord.ui.button(label='Hit', style=discord.ButtonStyle.green)
    async def hit_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message('❌ Not your game!', ephemeral=True)
            return
        if self.user_id not in active_blackjack:
            await interaction.response.send_message('❌ No active game found!', ephemeral=True)
            return
        game = active_blackjack[self.user_id]
        new_card = game['deck'].pop()
        game['player_hand'].append(new_card)
        player_value = calculate_hand_value(game['player_hand'])
        if player_value > 21:
            del active_blackjack[self.user_id]
            embed = discord.Embed(title='Blackjack', description=f'🔗 **Game ID:** {game["game_id"]}\n\n**I ♥️ Bet |**\n{format_gems(game["bet"])}\n\n**Your Hand**\n{format_hand(game["player_hand"])}\n\n**Player\'s Card Value**\nValue: {player_value}\n\n**Dealer\'s Hand**\n{format_hand(game["dealer_hand"])}\n\n**Dealer\'s Card Value**\nValue: {calculate_hand_value(game["dealer_hand"])}\n\n**📊 Status**\nYou drew {card_to_emoji(new_card)}  ! Your total: {player_value}\nResult: Player busts! You lose!', color=0xED4245, timestamp=datetime.utcnow())
            view = BlackjackPlayAgainView(self.user_id, game['bet'])
            await interaction.response.edit_message(embed=embed, view=view)
            new_balance = get_user_data(self.user_id)['balance']
            await log_game(interaction.guild, interaction.user, 'Blackjack', game['bet'], 'Lost (Bust)', -game['bet'], new_balance)
            return
        embed = discord.Embed(title='Blackjack', description=f'🔗 **Game ID:** {game["game_id"]}\n\n**I ♥️ Bet |**\n{format_gems(game["bet"])}\n\n**Your Hand**\n{format_hand(game["player_hand"])}\n\n**Player\'s Card Value**\nValue: {player_value}\n\n**Dealer\'s Hand**\n{format_hand(game["dealer_hand"], hide_second=True)}\n\n**📊 Status**\nYou drew {card_to_emoji(new_card)}  ! Your total: {player_value}', color=0x57F287, timestamp=datetime.utcnow())
        await interaction.response.edit_message(embed=embed, view=self)
    @discord.ui.button(label='Stand', style=discord.ButtonStyle.red)
    async def stand_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message('❌ Not your game!', ephemeral=True)
            return
        if self.user_id not in active_blackjack:
            await interaction.response.send_message('❌ No active game found!', ephemeral=True)
            return
        await self.finish_game(interaction)
    @discord.ui.button(label='Double Down', style=discord.ButtonStyle.blurple)
    async def double_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message('❌ Not your game!', ephemeral=True)
            return
        if self.user_id not in active_blackjack:
            await interaction.response.send_message('❌ No active game found!', ephemeral=True)
            return
        game = active_blackjack[self.user_id]
        user_data = get_user_data(self.user_id)
        if user_data['balance'] < game['bet']:
            await interaction.response.send_message(f'❌ Insufficient balance to double down!', ephemeral=True)
            return
        if len(game['player_hand']) != 2:
            await interaction.response.send_message('❌ You can only double down on your first two cards!', ephemeral=True)
            return
        await increment_wagered(self.user_id, game['bet'], interaction.guild, interaction.user)
        await update_balance(self.user_id, -game['bet'], interaction.guild, interaction.user)
        game['bet'] *= 2
        game['doubled'] = True
        save_data(bank_data)
        new_card = game['deck'].pop()
        game['player_hand'].append(new_card)
        player_value = calculate_hand_value(game['player_hand'])
        if player_value > 21:
            del active_blackjack[self.user_id]
            embed = discord.Embed(title='Blackjack', description=f'🔗 **Game ID:** {game["game_id"]}\n\n**I ♥️ Bet |**\n{format_gems(game["bet"])}\n\n**Your Hand**\n{format_hand(game["player_hand"])}\n\n**Player\'s Card Value**\nValue: {player_value}\n\n**Dealer\'s Hand**\n{format_hand(game["dealer_hand"])}\n\n**Dealer\'s Card Value**\nValue: {calculate_hand_value(game["dealer_hand"])}\n\n**📊 Status**\nYou drew {card_to_emoji(new_card)}  ! Your total: {player_value}\nResult: Player busts! You lose!', color=0xED4245, timestamp=datetime.utcnow())
            view = BlackjackPlayAgainView(self.user_id, game['bet'] // 2)
            await interaction.response.edit_message(embed=embed, view=view)
            new_balance = get_user_data(self.user_id)['balance']
            await log_game(interaction.guild, interaction.user, 'Blackjack', game['bet'], 'Lost (Double Down Bust)', -game['bet'], new_balance)
            return
        await self.finish_game(interaction)
    async def finish_game(self, interaction: discord.Interaction):
        game = active_blackjack[self.user_id]
        player_value = calculate_hand_value(game['player_hand'])
        dealer_hand = game['dealer_hand']
        dealer_value = calculate_hand_value(dealer_hand)
        status_msg = f"Dealer is thinking..."
        embed = discord.Embed(title='Blackjack', description=f'🔗 **Game ID:** {game["game_id"]}\n\n**I ♥️ Bet |**\n{format_gems(game["bet"])}\n\n**Your Hand**\n{format_hand(game["player_hand"])}\n\n**Player\'s Card Value**\nValue: {player_value}\n\n**Dealer\'s Hand**\n{format_hand(dealer_hand, hide_second=True)}\n\n**📊 Status**\n{status_msg}', color=0xFEE75C, timestamp=datetime.utcnow())
        await interaction.response.edit_message(embed=embed, view=None)
        await asyncio.sleep(1)
        while dealer_value < 17:
            new_card = game['deck'].pop()
            dealer_hand.append(new_card)
            dealer_value = calculate_hand_value(dealer_hand)
            await asyncio.sleep(1)
        if dealer_value > 21:
            result = 'win'
            payout = game['bet'] * 2
            profit = payout - game['bet']
            status_msg = f"Result: Dealer busts! You win!"
            color = 0x57F287
        elif dealer_value > player_value:
            result = 'lose'
            payout = 0
            profit = -game['bet']
            status_msg = f"Result: Dealer wins!"
            color = 0xED4245
        elif dealer_value < player_value:
            result = 'win'
            payout = game['bet'] * 2
            profit = payout - game['bet']
            status_msg = f"Result: You win!"
            color = 0x57F287
        else:
            result = 'push'
            payout = game['bet']
            profit = 0
            status_msg = f"Result: Push! Bet returned."
            color = 0xFEE75C
        if payout > 0:
            await update_balance(self.user_id, payout, interaction.guild, interaction.user)
        del active_blackjack[self.user_id]
        if result == 'win':
            title_text = f'🎉 **Congratulations! You Won at Blackjack!** 🎉\n\n🔗 **Game ID:** {game["game_id"]}\n\n**I ♥️ Bet |**\n{format_gems(game["bet"])}\n\n**I ♥️ Winnings |**\n{format_gems(payout)}'
        else:
            title_text = f'🔗 **Game ID:** {game["game_id"]}\n\n**I ♥️ Bet |**\n{format_gems(game["bet"])}'
        embed = discord.Embed(title='Blackjack', description=f'{title_text}\n\n**Your Hand**\n{format_hand(game["player_hand"])}\n\n**Player\'s Card Value**\nValue: {player_value}\n\n**Dealer\'s Hand**\n{format_hand(dealer_hand)}\n\n**Dealer\'s Card Value**\nValue: {dealer_value}\n\n**📊 Status**\n{status_msg}', color=color, timestamp=datetime.utcnow())
        view = BlackjackPlayAgainView(self.user_id, game['bet'] if not game['doubled'] else game['bet'] // 2)
        await interaction.edit_original_response(embed=embed, view=view)
        new_balance = get_user_data(self.user_id)['balance']
        await log_game(interaction.guild, interaction.user, 'Blackjack', game['bet'], result.capitalize(), profit, new_balance)

class BlackjackPlayAgainView(discord.ui.View):
    def __init__(self, user_id, bet_amount):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.bet_amount = bet_amount
    @discord.ui.button(label='Play Again', style=discord.ButtonStyle.primary)
    async def play_again_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message('❌ Not your game!', ephemeral=True)
            return
        user_data = get_user_data(self.user_id)
        if user_data['balance'] < self.bet_amount:
            await interaction.response.send_message(f'❌ Insufficient balance! You need {format_gems(self.bet_amount)} gems.', ephemeral=True)
            return
        if self.user_id in active_blackjack:
            await interaction.response.send_message('❌ You already have an active blackjack game!', ephemeral=True)
            return
        await interaction.response.defer()
        await increment_wagered(self.user_id, self.bet_amount, interaction.guild, interaction.user)
        await update_balance(self.user_id, -self.bet_amount, interaction.guild, interaction.user)
        save_data(bank_data)
        deck = create_deck()
        player_hand = [deck.pop(), deck.pop()]
        dealer_hand = [deck.pop(), deck.pop()]
        player_value = calculate_hand_value(player_hand)
        dealer_value = calculate_hand_value(dealer_hand)
        game_id = f"{interaction.id}"
        active_blackjack[self.user_id] = {'deck': deck, 'player_hand': player_hand, 'dealer_hand': dealer_hand, 'bet': self.bet_amount, 'game_id': game_id, 'doubled': False}
        if player_value == 21:
            if dealer_value == 21:
                await update_balance(self.user_id, self.bet_amount, interaction.guild, interaction.user)
                del active_blackjack[self.user_id]
                embed = discord.Embed(title='Blackjack', description=f'🔗 **Game ID:** {game_id}\n\n**I ♥️ Bet |**\n{format_gems(self.bet_amount)}\n\n**Your Hand**\n{format_hand(player_hand)}\n\n**Player\'s Card Value**\nValue: {player_value}\n\n**Dealer\'s Hand**\n{format_hand(dealer_hand)}\n\n**Dealer\'s Card Value**\nValue: {dealer_value}\n\n**📊 Status**\nBoth have Blackjack! Push!', color=0xFEE75C, timestamp=datetime.utcnow())
                await interaction.edit_original_response(embed=embed, view=self)
                new_balance = get_user_data(self.user_id)['balance']
                await log_game(interaction.guild, interaction.user, 'Blackjack', self.bet_amount, 'Push', 0, new_balance)
                return
            else:
                payout = int(self.bet_amount * 2.5)
                await update_balance(self.user_id, payout, interaction.guild, interaction.user)
                profit = payout - self.bet_amount
                del active_blackjack[self.user_id]
                embed = discord.Embed(title='Blackjack', description=f'🎉 **Congratulations! You Won at Blackjack!** 🎉\n\n🔗 **Game ID:** {game_id}\n\n**I ♥️ Bet |**\n{format_gems(self.bet_amount)}\n\n**I ♥️ Winnings |**\n{format_gems(payout)}\n\n**Your Hand**\n{format_hand(player_hand)}\n\n**Player\'s Card Value**\nValue: {player_value}\n\n**Dealer\'s Hand**\n{format_hand(dealer_hand)}\n\n**Dealer\'s Card Value**\nValue: {dealer_value}\n\n**📊 Status**\nResult: Blackjack! You win!', color=0x57F287, timestamp=datetime.utcnow())
                await interaction.edit_original_response(embed=embed, view=self)
                new_balance = get_user_data(self.user_id)['balance']
                await log_game(interaction.guild, interaction.user, 'Blackjack', self.bet_amount, 'Won (Blackjack)', profit, new_balance)
                return
        embed = discord.Embed(title='Blackjack', description=f'🔗 **Game ID:** {game_id}\n\n**I ♥️ Bet |**\n{format_gems(self.bet_amount)}\n\n**Your Hand**\n{format_hand(player_hand)}\n\n**Player\'s Card Value**\nValue: {player_value}\n\n**Dealer\'s Hand**\n{format_hand(dealer_hand, hide_second=True)}\n\n**📊 Status**\nYou drew {card_to_emoji(player_hand[1])}  ! Your total: {player_value}', color=0x57F287, timestamp=datetime.utcnow())
        view = BlackjackGameView(self.user_id)
        await interaction.edit_original_response(embed=embed, view=view)

DICE_EMOJI = ['⚀', '⚁', '⚂', '⚃', '⚄', '⚅']
DICE_PAYOUTS = {2: 6.0, 3: 4.0, 4: 3.0, 5: 2.4, 6: 2.0, 7: 1.71, 8: 1.5, 9: 1.33, 10: 1.2, 11: 1.09}

@bot.tree.command(name='dice', description='🎲 Roll the dice and win!')
@app_commands.describe(amount='Amount to bet', target='Target number (2-11, or "snake" for snake eyes)')
async def dice(interaction: discord.Interaction, amount: str, target: str):
    if not await check_server(interaction):
        return
    if is_game_disabled('dice'):
        embed = discord.Embed(title='🚫 Game Temporarily Disabled', description='This game mode has been temporarily disabled by an administrator.\n\nPlease be patient while we work on improvements!', color=0xED4245, timestamp=datetime.utcnow())
        embed.set_footer(text='Thank you for your understanding')
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    if has_active_withdraw_ticket(interaction.user.id):
        await interaction.response.send_message('❌ You cannot gamble while you have an active withdraw ticket!', ephemeral=True)
        return
    roblox_username = get_roblox_username(interaction.user.id)
    if not roblox_username:
        await interaction.response.send_message('❌ Please set your Roblox username first using `/roblox <username>`', ephemeral=True)
        return
    parsed_amount = parse_amount(amount)
    if parsed_amount is None or parsed_amount <= 0:
        await interaction.response.send_message('❌ Invalid amount!', ephemeral=True)
        return
    if parsed_amount < MIN_BET:
        await interaction.response.send_message(f'❌ Minimum bet is {format_gems(MIN_BET)} gems!', ephemeral=True)
        return
    if parsed_amount > MAX_BET:
        await interaction.response.send_message(f'❌ Maximum bet is {format_gems(MAX_BET)} gems!', ephemeral=True)
        return
    user_data = get_user_data(interaction.user.id)
    if user_data['balance'] < parsed_amount:
        await interaction.response.send_message(f'❌ Insufficient balance!', ephemeral=True)
        return
    target = target.lower().strip()
    if target == "snake" or target == "2":
        target_num = 2
        target_display = "Snake Eyes (2)"
    else:
        try:
            target_num = int(target)
            if target_num < 2 or target_num > 11:
                await interaction.response.send_message('❌ Target must be between 2 and 11!', ephemeral=True)
                return
            target_display = f"Under {target_num + 1}"
        except ValueError:
            await interaction.response.send_message('❌ Invalid target! Use a number 2-11 or "snake" for snake eyes.', ephemeral=True)
            return
    await interaction.response.defer()
    await increment_wagered(interaction.user.id, parsed_amount, interaction.guild, interaction.user)
    await update_balance(interaction.user.id, -parsed_amount, interaction.guild, interaction.user)
    save_data(bank_data)
    roll_embed = discord.Embed(title='🎲 Dice Game', description=f'**Rolling dice...**\n\n🎯 **Target:** {target_display}\n💰 **Bet Amount:** {format_gems(parsed_amount)} gems', color=0xFEE75C, timestamp=datetime.utcnow())
    roll_embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
    await interaction.followup.send(embed=roll_embed)
    msg = await interaction.original_response()
    await asyncio.sleep(1)
    die1 = random.randint(1, 6)
    die2 = random.randint(1, 6)
    total = die1 + die2
    dice_display = f"{DICE_EMOJI[die1-1]}  {DICE_EMOJI[die2-1]}"
    if target_num == 2:
        won = (total == 2)
        multiplier = DICE_PAYOUTS[2] if won else 0
    else:
        won = (total <= target_num)
        multiplier = DICE_PAYOUTS[target_num] if won else 0
    if won:
        payout = int(parsed_amount * multiplier)
        await update_balance(interaction.user.id, payout, interaction.guild, interaction.user)
        profit = payout - parsed_amount
        color = 0x57F287
        result_text = '🎉 **YOU WON!**'
    else:
        payout = 0
        profit = -parsed_amount
        color = 0xED4245
        result_text = '💔 **YOU LOST!**'
    new_balance = get_user_data(interaction.user.id)['balance']
    result_embed = discord.Embed(title=f'🎲 Dice Result', description=f'{result_text}\n\n**Dice Roll**\n{dice_display}\n**Total:** {total}\n\n🎯 **Target:** {target_display}\n💰 **Bet:** {format_gems(parsed_amount)} gems', color=color, timestamp=datetime.utcnow())
    result_embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
    if won:
        result_embed.add_field(name='✅ Multiplier', value=f'**{multiplier}x**', inline=True)
        result_embed.add_field(name='💎 Payout', value=f'**{format_gems(payout)} gems**', inline=True)
        result_embed.add_field(name='💰 Profit', value=f'**+{format_gems(profit)} gems**', inline=True)
    else:
        result_embed.add_field(name='❌ Loss', value=f'**{format_gems(profit)} gems**', inline=True)
    result_embed.set_footer(text=f'Game ID: {interaction.id}')
    view = DicePlayAgainView(interaction.user.id, parsed_amount, target_num)
    await msg.edit(embed=result_embed, view=view)
    await log_game(interaction.guild, interaction.user, 'Dice', parsed_amount, 'Won' if won else 'Lost', profit, new_balance)

class DicePlayAgainView(discord.ui.View):
    def __init__(self, user_id, bet_amount, target):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.bet_amount = bet_amount
        self.target = target
    @discord.ui.button(label='🔄 Play Again', style=discord.ButtonStyle.primary)
    async def play_again_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message('❌ Not your game!', ephemeral=True)
            return
        user_data = get_user_data(self.user_id)
        if user_data['balance'] < self.bet_amount:
            await interaction.response.send_message(f'❌ Insufficient balance! You need {format_gems(self.bet_amount)} gems.', ephemeral=True)
            return
        await interaction.response.defer()
        await increment_wagered(self.user_id, self.bet_amount, interaction.guild, interaction.user)
        await update_balance(self.user_id, -self.bet_amount, interaction.guild, interaction.user)
        save_data(bank_data)
        if self.target == 2:
            target_display = "Snake Eyes (2)"
        else:
            target_display = f"Under {self.target + 1}"
        roll_embed = discord.Embed(title='🎲 Dice Game', description=f'**Rolling dice...**\n\n🎯 **Target:** {target_display}\n💰 **Bet Amount:** {format_gems(self.bet_amount)} gems', color=0xFEE75C, timestamp=datetime.utcnow())
        roll_embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
        await interaction.edit_original_response(embed=roll_embed, view=None)
        await asyncio.sleep(1)
        die1 = random.randint(1, 6)
        die2 = random.randint(1, 6)
        total = die1 + die2
        dice_display = f"{DICE_EMOJI[die1-1]}  {DICE_EMOJI[die2-1]}"
        if self.target == 2:
            won = (total == 2)
            multiplier = DICE_PAYOUTS[2] if won else 0
        else:
            won = (total <= self.target)
            multiplier = DICE_PAYOUTS[self.target] if won else 0
        if won:
            payout = int(self.bet_amount * multiplier)
            await update_balance(self.user_id, payout, interaction.guild, interaction.user)
            profit = payout - self.bet_amount
            color = 0x57F287
            result_text = '🎉 **YOU WON!**'
        else:
            payout = 0
            profit = -self.bet_amount
            color = 0xED4245
            result_text = '💔 **YOU LOST!**'
        new_balance = get_user_data(self.user_id)['balance']
        result_embed = discord.Embed(title=f'🎲 Dice Result', description=f'{result_text}\n\n**Dice Roll**\n{dice_display}\n**Total:** {total}\n\n🎯 **Target:** {target_display}\n💰 **Bet:** {format_gems(self.bet_amount)} gems', color=color, timestamp=datetime.utcnow())
        result_embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
        if won:
            result_embed.add_field(name='✅ Multiplier', value=f'**{multiplier}x**', inline=True)
            result_embed.add_field(name='💎 Payout', value=f'**{format_gems(payout)} gems**', inline=True)
            result_embed.add_field(name='💰 Profit', value=f'**+{format_gems(profit)} gems**', inline=True)
        else:
            result_embed.add_field(name='❌ Loss', value=f'**{format_gems(profit)} gems**', inline=True)
        result_embed.set_footer(text=f'Game ID: {interaction.message.id}')
        await interaction.edit_original_response(embed=result_embed, view=self)
        await log_game(interaction.guild, interaction.user, 'Dice', self.bet_amount, 'Won' if won else 'Lost', profit, new_balance)

@bot.tree.command(name='mines', description='💣 Play Mines!')
@app_commands.describe(amount='Amount to bet', mines='Number of mines (1-24)')
async def mines(interaction: discord.Interaction, amount: str, mines: int):
    if not await check_server(interaction):
        return

    # Check if game is disabled
    if is_game_disabled('mines'):
        embed = discord.Embed(
            title='🚫 Game Temporarily Disabled',
            description='This game mode has been temporarily disabled by an administrator.\n\nPlease be patient while we work on improvements!',
            color=0xED4245,
            timestamp=datetime.utcnow())
        embed.set_footer(text='Thank you for your understanding')
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return

    if has_active_withdraw_ticket(interaction.user.id):
        await interaction.response.send_message(
            '❌ You cannot gamble while you have an active withdraw ticket!',
            ephemeral=True)
        return

    # Check if Roblox username is set
    roblox_username = get_roblox_username(interaction.user.id)
    if not roblox_username:
        await interaction.response.send_message(
            '❌ Please set your Roblox username first using `/roblox <username>`',
            ephemeral=True)
        return

    parsed_amount = parse_amount(amount)

    if parsed_amount is None or parsed_amount <= 0:
        await interaction.response.send_message('❌ Invalid amount!',
                                                ephemeral=True)
        return

    if parsed_amount < MIN_BET:
        await interaction.response.send_message(
            f'❌ Minimum bet is {format_gems(MIN_BET)} gems!', ephemeral=True)
        return

    if parsed_amount > MAX_BET:
        await interaction.response.send_message(
            f'❌ Maximum bet is {format_gems(MAX_BET)} gems!', ephemeral=True)
        return

    user_data = get_user_data(interaction.user.id)

    if user_data['balance'] < parsed_amount:
        await interaction.response.send_message(f'❌ Insufficient balance!',
                                                ephemeral=True)
        return

    mines_min = config.get('mines_min', 1)
    mines_max = config.get('mines_max', 24)

    if mines < mines_min or mines > mines_max:
        await interaction.response.send_message(
            f'❌ Mines must be between {mines_min}-{mines_max}!', ephemeral=True)
        return

    if interaction.user.id in active_mines:
        await interaction.response.send_message(
            '❌ You already have an active mines game!', ephemeral=True)
        return

    # Defer immediately to prevent timeout
    await interaction.response.defer()

    positions = list(range(25))  # 25 tiles (0-24)
    mine_positions = set(random.sample(positions, mines))

    active_mines[interaction.user.id] = {
        'bet': parsed_amount,
        'mines': mine_positions,
        'mine_count': mines,
        'revealed': set(),
        'multiplier': 1.0,
        'message_id': None
    }

    await increment_wagered(interaction.user.id, parsed_amount,
                            interaction.guild, interaction.user)
    await update_balance(interaction.user.id, -parsed_amount,
                         interaction.guild, interaction.user)

    embed = discord.Embed(
        title=f"💣 {interaction.user.display_name}'s Mines Game",
        description=
        f'Find the gems and avoid the mines!\n**Mines:** {mines}/25',
        color=0x2B2D31,
        timestamp=datetime.utcnow())
    embed.add_field(name='💰 Bet',
                    value=f'{format_gems(parsed_amount)} gems',
                    inline=True)
    embed.add_field(name='🎖️ Multiplier', value='1.00x', inline=True)
    embed.add_field(name='💎 Potential Win',
                    value=f'{format_gems(parsed_amount)} gems',
                    inline=True)
    embed.add_field(name='✅ Tiles Revealed', value='0', inline=True)
    embed.add_field(name='💣 Mines Left', value=f'{mines}', inline=True)
    embed.set_footer(text=f'Game ID: {interaction.id}')

    view = MinesView(interaction.user.id)
    await interaction.followup.send(embed=embed, view=view)

    msg = await interaction.original_response()
    active_mines[interaction.user.id]['message_id'] = msg.id

    # Send cashout button as separate reply to the mines message
    cashout_view = MinesCashoutView(interaction.user.id)
    await msg.reply('💰 **Cashout**', view=cashout_view)


class MinesView(discord.ui.View):

    def __init__(self, user_id):
        super().__init__(timeout=300)
        self.user_id = user_id

        # Create 25 tile buttons in a 5x5 grid
        for i in range(25):
            button = discord.ui.Button(label='⬜',
                                       style=discord.ButtonStyle.secondary,
                                       row=i // 5,
                                       custom_id=f'mine_{i}')
            button.callback = self.make_callback(i)
            self.add_item(button)

    def make_callback(self, position):

        async def callback(interaction: discord.Interaction):
            if interaction.user.id != self.user_id:
                await interaction.response.send_message('❌ Not your game!',
                                                        ephemeral=True)
                return

            if self.user_id not in active_mines:
                await interaction.response.send_message('❌ No active game!',
                                                        ephemeral=True)
                return

            game = active_mines[self.user_id]

            if position in game['revealed']:
                await interaction.response.send_message('❌ Already revealed!',
                                                        ephemeral=True)
                return

            game['revealed'].add(position)

            for item in self.children:
                if item.custom_id == f'mine_{position}':
                    if position in game['mines']:
                        # Hit a mine - game over - show all bombs and safe spots
                        for btn in self.children:
                            if btn.custom_id and btn.custom_id.startswith(
                                    'mine_'):
                                pos = int(btn.custom_id.split('_')[1])
                                if pos in game['mines']:
                                    if pos == position:
                                        btn.label = '💥'
                                        btn.style = discord.ButtonStyle.danger
                                    else:
                                        btn.label = '💣'
                                        btn.style = discord.ButtonStyle.danger
                                elif pos in game['revealed']:
                                    btn.label = '💎'
                                    btn.style = discord.ButtonStyle.success
                                else:
                                    # Show unrevealed safe spots
                                    btn.label = '💎'
                                    btn.style = discord.ButtonStyle.success
                                btn.disabled = True

                        bet_amount = game['bet']
                        mine_count = game['mine_count']
                        del active_mines[self.user_id]

                        embed = discord.Embed(
                            title=
                            f"💥 {interaction.user.display_name}'s Mines Game",
                            description=
                            f'**BOOM! You hit a mine!**\n\nBetter luck next time!',
                            color=0xED4245,
                            timestamp=datetime.utcnow())
                        embed.add_field(
                            name='💰 Bet',
                            value=f'{format_gems(bet_amount)} gems',
                            inline=True)
                        embed.add_field(
                            name='💔 Lost',
                            value=f'{format_gems(bet_amount)} gems',
                            inline=True)
                        embed.add_field(name='✅ Tiles Found',
                                        value=f'{len(game["revealed"]) - 1}',
                                        inline=True)
                        embed.set_footer(
                            text=f'Game ID: {interaction.message.id}')

                        for btn in self.children:
                            btn.disabled = True

                        await interaction.response.edit_message(embed=embed,
                                                                view=self)

                        # Send play again as a separate reply message
                        play_again_embed = discord.Embed(
                            title='🔄 Play Again?',
                            description=
                            f'**Bet:** {format_gems(bet_amount)} gems\n**Mines:** {mine_count}',
                            color=0x5865F2)
                        play_again_view = MinesPlayAgainView(
                            self.user_id, bet_amount, mine_count)
                        await interaction.followup.send(embed=play_again_embed,
                                                        view=play_again_view)

                        new_balance = get_user_data(self.user_id)['balance']
                        await log_game(interaction.guild, interaction.user,
                                       'Mines', bet_amount, 'Lost',
                                       -bet_amount, new_balance)
                        return
                    else:
                        # Found a gem
                        item.label = '💎'
                        item.style = discord.ButtonStyle.success
                        item.disabled = True

                        tiles_revealed = len(game['revealed'])
                        mine_count = game['mine_count']

                        # Mines multiplier table (25 boxes)
                        # MINES_MULTIPLIERS[mine_count][tiles_revealed - 1]
                        MINES_MULTIPLIERS = {
                            1: [
                                1, 1.0135, 1.0227, 1.0714, 1.1250, 1.1842,
                                1.2500, 1.3235, 1.4063, 1.5000, 1.6071, 1.7308,
                                1.8750, 2.0455, 2.2500, 2.5000, 2.8125, 3.2143,
                                3.7500, 4.5000, 5.6250, 7.5000, 11.2500, 22.5000
                            ],  
                            2: [
                                1.00, 1.07, 1.17, 1.29, 1.42, 1.58, 1.76, 1.99,
                                2.25, 2.57, 2.97, 3.46, 4.09, 4.91, 6.00, 7.50,
                                9.64, 12.86, 18.00, 27.00, 45.00, 90.00, 270.00
                            ],
                            3: [
                                1.17, 1.29, 1.42, 1.58, 1.76, 1.99, 2.25, 2.57,
                                2.97, 3.46, 4.09, 4.91, 6.00, 7.50, 9.64, 12.86,
                                18.00, 27.00, 45.00, 90.00, 270.00
                            ],
                            4: [
                                1.29, 1.42, 1.58, 1.76, 1.99, 2.25, 2.57, 2.97,
                                3.46, 4.09, 4.91, 6.00, 7.50, 9.64, 12.86, 18.00,
                                27.00, 45.00, 90.00, 270.00
                            ],
                            5: [
                                1.42, 1.58, 1.76, 1.99, 2.25, 2.57, 2.97, 3.46,
                                4.09, 4.91, 6.00, 7.50, 9.64, 12.86, 18.00, 27.00,
                                45.00, 90.00, 270.00
                            ],
                            6: [
                                1.58, 1.76, 1.99, 2.25, 2.57, 2.97, 3.46, 4.09,
                                4.91, 6.00, 7.50, 9.64, 12.86, 18.00, 27.00,
                                45.00, 90.00, 270.00
                            ],
                            7: [
                                1.76, 1.99, 2.25, 2.57, 2.97, 3.46, 4.09, 4.91,
                                6.00, 7.50, 9.64, 12.86, 18.00, 27.00, 45.00,
                                90.00, 270.00
                            ],
                            8: [
                                1.99, 2.25, 2.57, 2.97, 3.46, 4.09, 4.91, 6.00,
                                7.50, 9.64, 12.86, 18.00, 27.00, 45.00, 90.00, 270.00
                            ],
                            9: [
                                2.25, 2.57, 2.97, 3.46, 4.09, 4.91, 6.00, 7.50,
                                9.64, 12.86, 18.00, 27.00, 45.00, 90.00, 270.00
                            ],
                            10: [
                                2.57, 2.97, 3.46, 4.09, 4.91, 6.00, 7.50, 9.64,
                                12.86, 18.00, 27.00, 45.00, 90.00, 270.00
                            ],
                            11: [
                                2.97, 3.46, 4.09, 4.91, 6.00, 7.50, 9.64, 12.86,
                                18.00, 27.00, 45.00, 90.00, 270.00
                            ],
                            12: [
                                3.46, 4.09, 4.91, 6.00, 7.50, 9.64, 12.86, 18.00,
                                27.00, 45.00, 90.00, 270.00
                            ],
                            13: [
                                4.09, 4.91, 6.00, 7.50, 9.64, 12.86, 18.00, 27.00,
                                45.00, 90.00, 270.00
                            ],
                            14: [
                                4.91, 6.00, 7.50, 9.64, 12.86, 18.00, 27.00, 45.00,
                                90.00, 270.00
                            ],
                            15: [
                                6.00, 7.50, 9.64, 12.86, 18.00, 27.00, 45.00, 90.00, 270.00
                            ],
                            16: [
                                7.50, 9.64, 12.86, 18.00, 27.00, 45.00, 90.00, 270.00
                            ],
                            17: [
                                9.64, 12.86, 18.00, 27.00, 45.00, 90.00, 270.00
                            ],
                            18: [
                                12.86, 18.00, 27.00, 45.00, 90.00, 270.00
                            ],
                            19: [
                                18.00, 27.00, 45.00, 90.00, 270.00
                            ],
                            20: [
                                27.00, 45.00, 90.00, 270.00
                            ],
                            21: [
                                45.00, 90.00, 270.00
                            ],
                            22: [
                                90.00, 270.00
                            ],
                            23: [
                                270.00
                            ],
                            24: [22.5]
                        }

                        # Get the exact multiplier from the table
                        if mine_count in MINES_MULTIPLIERS and tiles_revealed > 0 and tiles_revealed <= len(
                                MINES_MULTIPLIERS[mine_count]):
                            game['multiplier'] = MINES_MULTIPLIERS[mine_count][
                                tiles_revealed - 1]
                        else:
                            game['multiplier'] = 1.0

                        # Calculate next multiplier
                        if mine_count in MINES_MULTIPLIERS and tiles_revealed < len(
                                MINES_MULTIPLIERS[mine_count]):
                            next_multiplier = MINES_MULTIPLIERS[mine_count][
                                tiles_revealed]
                        else:
                            next_multiplier = game['multiplier']

                        winnings = int(game['bet'] * game['multiplier'])
                        next_win = int(game['bet'] * next_multiplier)

                        embed = discord.Embed(
                            title=
                            f"💎 {interaction.user.display_name}'s Mines Game",
                            description=
                            f'Nice! You found a gem!\n**Mines:** {mine_count}/25',
                            color=0x57F287,
                            timestamp=datetime.utcnow())
                        embed.add_field(
                            name='💰 Bet',
                            value=f'{format_gems(game["bet"])} gems',
                            inline=True)
                        embed.add_field(name='🎖️ Multiplier',
                                        value=f'{game["multiplier"]:.2f}x',
                                        inline=True)
                        embed.add_field(name='💎 Current Win',
                                        value=f'{format_gems(winnings)} gems',
                                        inline=True)
                        embed.add_field(name='✅ Tiles Revealed',
                                        value=f'{tiles_revealed}',
                                        inline=True)
                        embed.add_field(name='👉 Next Win',
                                        value=f'{format_gems(next_win)} gems',
                                        inline=True)
                        embed.set_footer(
                            text=f'Game ID: {interaction.message.id}')

                        await interaction.response.edit_message(embed=embed,
                                                                view=self)
                        return

            await interaction.response.defer()

        return callback


class MinesCashoutView(discord.ui.View):

    def __init__(self, user_id):
        super().__init__(timeout=300)
        self.user_id = user_id

    @discord.ui.button(label='💰 Cashout', style=discord.ButtonStyle.green)
    async def cashout_button(self, interaction: discord.Interaction,
                             button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message('❌ Not your game!',
                                                    ephemeral=True)
            return

        if self.user_id not in active_mines:
            await interaction.response.send_message('❌ No active game!',
                                                    ephemeral=True)
            return

        game = active_mines[self.user_id]

        if len(game['revealed']) < 1:
            await interaction.response.send_message(
                '❌ Reveal at least 1 tile first!', ephemeral=True)
            return

        # Delete game FIRST to prevent double cashout exploit
        bet_amount = game['bet']
        mine_count = game['mine_count']
        multiplier = game['multiplier']
        message_id = game['message_id']
        mines_set = game['mines']
        revealed_count = len(game['revealed'])
        del active_mines[self.user_id]
        
        winnings = int(bet_amount * multiplier)
        profit = winnings - bet_amount
        await update_balance(self.user_id, winnings, interaction.guild,
                             interaction.user)

        # Get the mines game message
        channel = interaction.channel

        try:
            mines_message = await channel.fetch_message(message_id)

            # Create updated view with all tiles revealed
            updated_view = MinesView(self.user_id)
            for btn in updated_view.children:
                if btn.custom_id and btn.custom_id.startswith('mine_'):
                    pos = int(btn.custom_id.split('_')[1])
                    if pos in mines_set:
                        btn.label = '💣'
                        btn.style = discord.ButtonStyle.danger
                    else:
                        btn.label = '💎'
                        btn.style = discord.ButtonStyle.success
                    btn.disabled = True

            embed = discord.Embed(
                title=f"💰 {interaction.user.display_name}'s Mines Game",
                description=
                f'**Successfully cashed out!**\n\nYou played it safe and won!',
                color=0x57F287,
                timestamp=datetime.utcnow())
            embed.add_field(name='💰 Bet',
                            value=f'{format_gems(bet_amount)} gems',
                            inline=True)
            embed.add_field(name='🎖️ Multiplier',
                            value=f'{multiplier:.2f}x',
                            inline=True)
            embed.add_field(name='💎 Won',
                            value=f'{format_gems(winnings)} gems',
                            inline=True)
            embed.add_field(name='📈 Profit',
                            value=f'+{format_gems(profit)} gems',
                            inline=True)
            embed.add_field(name='✅ Tiles Found',
                            value=f'{revealed_count}',
                            inline=True)
            embed.set_footer(text=f'Game ID: {message_id}')

            # Update the mines game message
            await mines_message.edit(embed=embed, view=updated_view)

            # Disable cashout button
            button.disabled = True
            await interaction.response.edit_message(view=self)

            new_balance = get_user_data(self.user_id)['balance']
            await log_game(interaction.guild, interaction.user, 'Mines',
                           bet_amount, 'Won', profit, new_balance)

            # Send play again as a separate reply message
            play_again_embed = discord.Embed(
                title='🔄 Play Again?',
                description=
                f'**Bet:** {format_gems(bet_amount)} gems\n**Mines:** {mine_count}',
                color=0x5865F2)
            play_again_view = MinesPlayAgainView(self.user_id, bet_amount,
                                                 mine_count)
            await interaction.followup.send(embed=play_again_embed,
                                            view=play_again_view)

        except Exception as e:
            await interaction.response.send_message(f'❌ Error: {e}',
                                                    ephemeral=True)


class MinesPlayAgainView(discord.ui.View):

    def __init__(self, user_id, bet_amount, mine_count):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.bet_amount = bet_amount
        self.mine_count = mine_count

    @discord.ui.button(label='🔄 Play Again', style=discord.ButtonStyle.primary)
    async def play_again_button(self, interaction: discord.Interaction,
                                button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message('❌ Not your game!',
                                                    ephemeral=True)
            return

        if self.user_id in active_mines:
            await interaction.response.send_message(
                '❌ You already have an active mines game!', ephemeral=True)
            return

        user_data = get_user_data(self.user_id)
        if user_data['balance'] < self.bet_amount:
            await interaction.response.send_message(
                f'❌ Insufficient balance! You need {format_gems(self.bet_amount)} gems.',
                ephemeral=True)
            return

        # Disable the button to prevent double-clicks
        button.disabled = True
        await interaction.response.edit_message(view=self)

        positions = list(range(25))  # 25 tiles
        mine_positions = set(random.sample(positions, self.mine_count))

        active_mines[self.user_id] = {
            'bet': self.bet_amount,
            'mines': mine_positions,
            'mine_count': self.mine_count,
            'revealed': set(),
            'multiplier': 1.0,
            'message_id': None
        }

        await increment_wagered(self.user_id, self.bet_amount,
                                interaction.guild, interaction.user)
        await update_balance(self.user_id, -self.bet_amount, interaction.guild,
                             interaction.user)

        embed = discord.Embed(
            title=f"💣 {interaction.user.display_name}'s Mines Game",
            description=
            f'Find the gems and avoid the mines!\n**Mines:** {self.mine_count}/25',
            color=0x2B2D31,
            timestamp=datetime.utcnow())
        embed.add_field(name='💰 Bet',
                        value=f'{format_gems(self.bet_amount)} gems',
                        inline=True)
        embed.add_field(name='🎖️ Multiplier', value='1.00x', inline=True)
        embed.add_field(name='💎 Potential Win',
                        value=f'{format_gems(self.bet_amount)} gems',
                        inline=True)
        embed.add_field(name='✅ Tiles Revealed', value='0', inline=True)
        embed.add_field(name='💣 Mines Left',
                        value=f'{self.mine_count}',
                        inline=True)
        embed.set_footer(text=f'Game ID: {interaction.id}')

        view = MinesView(self.user_id)
        msg = await interaction.followup.send(embed=embed, view=view)

        active_mines[self.user_id]['message_id'] = msg.id

        # Send cashout button as separate reply to the mines message
        cashout_view = MinesCashoutView(self.user_id)
        await msg.reply('💰 **Cashout**', view=cashout_view)


@bot.tree.command(name='towers', description='🗼 Play Towers!')
@app_commands.describe(amount='Amount to bet')
async def towers(interaction: discord.Interaction, amount: str):
    if not await check_server(interaction):
        return

    # Check if game is disabled
    if is_game_disabled('towers'):
        embed = discord.Embed(
            title='🚫 Game Temporarily Disabled',
            description='This game mode has been temporarily disabled by an administrator.\n\nPlease be patient while we work on improvements!',
            color=0xED4245,
            timestamp=datetime.utcnow())
        embed.set_footer(text='Thank you for your understanding')
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return

    if has_active_withdraw_ticket(interaction.user.id):
        await interaction.response.send_message(
            '❌ You cannot gamble while you have an active withdraw ticket!',
            ephemeral=True)
        return

    # Check if Roblox username is set
    roblox_username = get_roblox_username(interaction.user.id)
    if not roblox_username:
        await interaction.response.send_message(
            '❌ Please set your Roblox username first using `/roblox <username>`',
            ephemeral=True)
        return

    parsed_amount = parse_amount(amount)

    if parsed_amount is None or parsed_amount <= 0:
        await interaction.response.send_message('❌ Invalid amount!',
                                                ephemeral=True)
        return

    if parsed_amount < MIN_BET:
        await interaction.response.send_message(
            f'❌ Minimum bet is {format_gems(MIN_BET)} gems!', ephemeral=True)
        return

    if parsed_amount > MAX_BET:
        await interaction.response.send_message(
            f'❌ Maximum bet is {format_gems(MAX_BET)} gems!', ephemeral=True)
        return

    user_data = get_user_data(interaction.user.id)

    if user_data['balance'] < parsed_amount:
        await interaction.response.send_message(f'❌ Insufficient balance!',
                                                ephemeral=True)
        return

    if interaction.user.id in active_towers:
        await interaction.response.send_message(
            '❌ You already have an active towers game!', ephemeral=True)
        return

    # Defer immediately to prevent timeout
    await interaction.response.defer()

    # Generate tower: levels 0-6 have 1 bomb, level 7 (last row) has 1 bomb
    tower = []
    for i in range(8):
        bomb_position = random.randint(
            0, 2)  # Only 1 bomb per row (including last level)
        tower.append({bomb_position})

    active_towers[interaction.user.id] = {
        'bet': parsed_amount,
        'tower': tower,  # Each level has set of bomb positions
        'level': 0,
        'multiplier': 1.0,
        'path': []
    }

    await increment_wagered(interaction.user.id, parsed_amount,
                            interaction.guild, interaction.user)
    await update_balance(interaction.user.id, -parsed_amount,
                         interaction.guild, interaction.user)

    tower_visual = []
    for i in range(7, -1, -1):
        tower_visual.append('⬜ ⬜ ⬜')

    embed = discord.Embed(title=f'🗼 Towers | {interaction.user.display_name}',
                          description='```\n' + '\n'.join(tower_visual) +
                          '\n```',
                          color=0x2B2D31,
                          timestamp=datetime.utcnow())
    embed.add_field(name='💰 Bet',
                    value=f'{format_gems(parsed_amount)} gems',
                    inline=True)
    embed.add_field(name='🎖️ Multiplier', value='1.00x', inline=True)
    embed.add_field(name='🏆 Level', value='0/8', inline=True)
    embed.add_field(name='💎 Current Win',
                    value=f'{format_gems(parsed_amount)} gems',
                    inline=True)
    embed.add_field(name='👉 Next Win',
                    value=f'{format_gems(int(parsed_amount * 1.380))} gems',
                    inline=True)
    embed.set_footer(text=f'Game ID: {interaction.id}')

    view = TowersView(interaction.user.id)
    await interaction.followup.send(embed=embed, view=view)


class TowersView(discord.ui.View):

    def __init__(self, user_id):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.update_display()

    def update_display(self):
        self.clear_items()

        if self.user_id not in active_towers:
            return

        game = active_towers[self.user_id]

        if game['level'] < 8:
            left_btn = discord.ui.Button(label='◀️ Left',
                                         style=discord.ButtonStyle.primary,
                                         row=0)
            left_btn.callback = lambda i: self.choice_callback(i, 0)
            self.add_item(left_btn)

            middle_btn = discord.ui.Button(label='🔼 Middle',
                                           style=discord.ButtonStyle.primary,
                                           row=0)
            middle_btn.callback = lambda i: self.choice_callback(i, 1)
            self.add_item(middle_btn)

            right_btn = discord.ui.Button(label='▶️ Right',
                                          style=discord.ButtonStyle.primary,
                                          row=0)
            right_btn.callback = lambda i: self.choice_callback(i, 2)
            self.add_item(right_btn)

        if game['level'] > 0 and game['level'] < 8:
            cashout_btn = discord.ui.Button(label='💰 Cashout',
                                            style=discord.ButtonStyle.green,
                                            row=1)
            cashout_btn.callback = self.cashout_callback
            self.add_item(cashout_btn)

    async def choice_callback(self, interaction: discord.Interaction,
                              choice: int):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message('❌ Not your game!',
                                                    ephemeral=True)
            return

        if self.user_id not in active_towers:
            await interaction.response.send_message('❌ No active game!',
                                                    ephemeral=True)
            return

        # Defer immediately to prevent timeout
        await interaction.response.defer()

        game = active_towers[self.user_id]
        level = game['level']
        bomb_positions = game['tower'][level]

        game['path'].append(choice)

        # Check if hit a bomb
        hit_bomb = choice in bomb_positions
        if not hit_bomb:  # Safe choice (not a bomb)
            game['level'] += 1

            # Custom multipliers for each level
            level_multipliers = [
                1.380, 1.904, 2.628, 3.625, 5.000, 6.901, 9.523, 13.153
            ]
            game['multiplier'] = level_multipliers[game['level'] - 1]

            tower_visual = []
            for lv in range(7, -1, -1):
                if lv < len(game['path']):
                    # Only show the safe path chosen, not the bombs
                    row = ['⬜', '⬜', '⬜']
                    row[game['path'][lv]] = '✅'
                    tower_visual.append(' '.join(row))
                else:
                    tower_visual.append('⬜ ⬜ ⬜')

            if game['level'] >= 8:
                # Completed all levels!
                winnings = int(game['bet'] * game['multiplier'])
                profit = winnings - game['bet']
                await update_balance(self.user_id, winnings, interaction.guild,
                                     interaction.user)
                del active_towers[self.user_id]

                embed = discord.Embed(
                    title=f'🏆 Towers | {interaction.user.display_name}',
                    description='```\n' + '\n'.join(tower_visual) +
                    '\n```\n**🎉 PERFECT RUN! You reached the top!**',
                    color=0xFEE75C,
                    timestamp=datetime.utcnow())
                embed.add_field(name='💰 Bet',
                                value=f'{format_gems(game["bet"])} gems',
                                inline=True)
                embed.add_field(name='🎖️ Multiplier',
                                value=f'{game["multiplier"]:.1f}x',
                                inline=True)
                embed.add_field(name='💎 Won',
                                value=f'{format_gems(winnings)} gems',
                                inline=True)
                embed.add_field(name='📈 Profit',
                                value=f'+{format_gems(profit)} gems',
                                inline=True)
                embed.add_field(name='🏆 Level', value='8/8 ✅', inline=True)
                embed.set_footer(text=f'Game ID: {interaction.message.id}')

                bet_amount = game['bet']
                for btn in self.children:
                    btn.disabled = True

                await interaction.edit_original_response(embed=embed,
                                                         view=None)

                new_balance = get_user_data(self.user_id)['balance']
                await log_game(interaction.guild, interaction.user, 'Towers',
                               bet_amount, 'Won (Perfect)', profit,
                               new_balance)

                # Send play again as a separate reply message
                play_again_embed = discord.Embed(
                    title='🔄 Play Again?',
                    description=f'**Bet:** {format_gems(bet_amount)} gems',
                    color=0x5865F2)
                play_again_view = TowersPlayAgainView(self.user_id, bet_amount)
                await interaction.followup.send(embed=play_again_embed,
                                                view=play_again_view)
            else:
                winnings = int(game['bet'] * game['multiplier'])
                level_multipliers = [
                    1.380, 1.904, 2.628, 3.625, 5.000, 6.901, 9.523, 13.153
                ]
                next_winnings = int(game['bet'] *
                                    level_multipliers[game['level']])

                embed = discord.Embed(
                    title=f'🗼 Towers | {interaction.user.display_name}',
                    description='```\n' + '\n'.join(tower_visual) +
                    '\n```\n**✅ Correct! Keep climbing!**',
                    color=0x57F287,
                    timestamp=datetime.utcnow())
                embed.add_field(name='💰 Bet',
                                value=f'{format_gems(game["bet"])} gems',
                                inline=True)
                embed.add_field(name='🎖️ Multiplier',
                                value=f'{game["multiplier"]:.1f}x',
                                inline=True)
                embed.add_field(name='🏆 Level',
                                value=f'{game["level"]}/8',
                                inline=True)
                embed.add_field(name='💎 Current Win',
                                value=f'{format_gems(winnings)} gems',
                                inline=True)
                embed.add_field(name='👉 Next Win',
                                value=f'{format_gems(next_winnings)} gems',
                                inline=True)
                embed.set_footer(text=f'Game ID: {interaction.message.id}')

                self.update_display()
                await interaction.edit_original_response(embed=embed,
                                                         view=self)
        else:
            # Wrong choice - NOW show bombs and safe paths
            tower_visual = []
            for lv in range(7, -1, -1):
                if lv < len(game['path']) - 1:
                    # Previous levels - show all bombs and safe spots, highlight the path taken
                    row = ['⬜', '⬜', '⬜']
                    for pos in range(3):
                        if pos == game['path'][lv]:
                            row[pos] = '✅'  # The path taken
                        elif pos in game['tower'][lv]:
                            row[pos] = '💣'  # Bombs
                        else:
                            row[pos] = '💎'  # Other safe spots
                    tower_visual.append(' '.join(row))
                elif lv == len(game['path']) - 1:
                    # Current level - show bomb hit and safe spots
                    row = ['⬜', '⬜', '⬜']
                    for pos in range(3):
                        if pos in bomb_positions:
                            if pos == choice:
                                row[pos] = '💥'  # Show where they clicked the bomb
                            else:
                                row[pos] = '💣'  # Show the bomb (shouldn't happen since 1 bomb per row)
                        elif pos == choice:
                            row[pos] = '❌'  # Should never happen - clicked safe but lost somehow
                        else:
                            row[pos] = '💎'  # Show safe spots
                    tower_visual.append(' '.join(row))
                else:
                    # Future levels - show all bombs
                    row = ['⬜', '⬜', '⬜']
                    for pos in range(3):
                        if pos in game['tower'][lv]:
                            row[pos] = '💣'
                        else:
                            row[pos] = '💎'
                    tower_visual.append(' '.join(row))

            bet_amount = game['bet']
            del active_towers[self.user_id]

            embed = discord.Embed(
                title=f'💥 Towers | {interaction.user.display_name}',
                description='```\n' + '\n'.join(tower_visual) +
                '\n```\n**💥 BOOM! Wrong path!**',
                color=0xED4245,
                timestamp=datetime.utcnow())
            embed.add_field(name='💰 Bet',
                            value=f'{format_gems(bet_amount)} gems',
                            inline=True)
            embed.add_field(name='🏆 Level Reached',
                            value=f'{game["level"]}/8',
                            inline=True)
            embed.add_field(name='💔 Lost',
                            value=f'{format_gems(bet_amount)} gems',
                            inline=True)
            embed.set_footer(text=f'Game ID: {interaction.message.id}')

            for btn in self.children:
                btn.disabled = True

            await interaction.edit_original_response(embed=embed, view=None)

            new_balance = get_user_data(self.user_id)['balance']
            await log_game(interaction.guild, interaction.user, 'Towers',
                           bet_amount, 'Lost', -bet_amount, new_balance)

            # Send play again as a separate reply message
            play_again_embed = discord.Embed(
                title='🔄 Play Again?',
                description=f'**Bet:** {format_gems(bet_amount)} gems',
                color=0x5865F2)
            play_again_view = TowersPlayAgainView(self.user_id, bet_amount)
            await interaction.followup.send(embed=play_again_embed,
                                            view=play_again_view)

    async def cashout_callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message('❌ Not your game!',
                                                    ephemeral=True)
            return

        if self.user_id not in active_towers:
            await interaction.response.send_message('❌ No active game!',
                                                    ephemeral=True)
            return

        # Defer immediately to prevent timeout
        await interaction.response.defer()

        game = active_towers[self.user_id]

        if game['level'] == 0:
            await interaction.followup.send('❌ Climb at least 1 level!',
                                            ephemeral=True)
            return

        # Delete game FIRST to prevent double cashout exploit
        bet_amount = game['bet']
        multiplier = game['multiplier']
        tower_data = game['tower']
        path_data = game['path']
        level = game['level']
        del active_towers[self.user_id]
        
        winnings = int(bet_amount * multiplier)
        profit = winnings - bet_amount
        await update_balance(self.user_id, winnings, interaction.guild,
                             interaction.user)

        # Show all bombs and safe spots after cashout
        tower_visual = []
        for lv in range(7, -1, -1):
            row = ['⬜', '⬜', '⬜']
            if lv < len(path_data):
                # Completed level - show all bombs and safe spots, highlight the safe path taken
                for pos in range(3):
                    if pos == path_data[lv]:
                        row[pos] = '✅'  # The path taken
                    elif pos in tower_data[lv]:
                        row[pos] = '💣'  # Bombs
                    else:
                        row[pos] = '💎'  # Other safe spots
            else:
                # Uncompleted level - show all bombs and safe spots
                for pos in range(3):
                    if pos in tower_data[lv]:
                        row[pos] = '💣'
                    else:
                        row[pos] = '💎'
            tower_visual.append(' '.join(row))

        embed = discord.Embed(
            title=f'💰 Towers | {interaction.user.display_name}',
            description='```\n' + '\n'.join(tower_visual) +
            '\n```\n**💰 Cashed out successfully!**',
            color=0x57F287,
            timestamp=datetime.utcnow())
        embed.add_field(name='💰 Bet',
                        value=f'{format_gems(bet_amount)} gems',
                        inline=True)
        embed.add_field(name='🎖️ Multiplier',
                        value=f'{multiplier:.1f}x',
                        inline=True)
        embed.add_field(name='🏆 Level',
                        value=f'{level}/8',
                        inline=True)
        embed.add_field(name='💎 Won',
                        value=f'{format_gems(winnings)} gems',
                        inline=True)
        embed.add_field(name='📈 Profit',
                        value=f'+{format_gems(profit)} gems',
                        inline=True)
        embed.set_footer(text=f'Game ID: {interaction.message.id}')

        for btn in self.children:
            btn.disabled = True

        await interaction.edit_original_response(embed=embed, view=None)
        new_balance = get_user_data(self.user_id)['balance']
        await log_game(interaction.guild, interaction.user, 'Towers',
                       bet_amount, 'Won', profit, new_balance)

        # Send play again as a separate reply message
        play_again_embed = discord.Embed(
            title='🔄 Play Again?',
            description=f'**Bet:** {format_gems(bet_amount)} gems',
            color=0x5865F2)
        play_again_view = TowersPlayAgainView(self.user_id, bet_amount)
        await interaction.followup.send(embed=play_again_embed,
                                        view=play_again_view)


class TowersPlayAgainView(discord.ui.View):

    def __init__(self, user_id, bet_amount):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.bet_amount = bet_amount

    @discord.ui.button(label='🔄 Play Again', style=discord.ButtonStyle.primary)
    async def play_again_button(self, interaction: discord.Interaction,
                                button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message('❌ Not your game!',
                                                    ephemeral=True)
            return

        if self.user_id in active_towers:
            await interaction.response.send_message(
                '❌ You already have an active towers game!', ephemeral=True)
            return

        user_data = get_user_data(self.user_id)
        if user_data['balance'] < self.bet_amount:
            await interaction.response.send_message(
                f'❌ Insufficient balance! You need {format_gems(self.bet_amount)} gems.',
                ephemeral=True)
            return

        # Disable the button to prevent double-clicks
        button.disabled = True
        await interaction.response.edit_message(view=self)

        # Generate new tower: all levels have 1 bomb, 2 safe spots
        tower = []
        for i in range(8):
            bomb_position = random.randint(0, 2)  # Only 1 bomb per row
            tower.append({bomb_position})

        active_towers[self.user_id] = {
            'bet': self.bet_amount,
            'tower': tower,
            'level': 0,
            'multiplier': 1.0,
            'path': []
        }

        await increment_wagered(self.user_id, self.bet_amount,
                                interaction.guild, interaction.user)
        await update_balance(self.user_id, -self.bet_amount, interaction.guild,
                             interaction.user)

        tower_visual = []
        for i in range(7, -1, -1):
            tower_visual.append('⬜ ⬜ ⬜')

        embed = discord.Embed(
            title=f'🗼 Towers | {interaction.user.display_name}',
            description='```\n' + '\n'.join(tower_visual) + '\n```',
            color=0x2B2D31,
            timestamp=datetime.utcnow())
        embed.add_field(name='💰 Bet',
                        value=f'{format_gems(self.bet_amount)} gems',
                        inline=True)
        embed.add_field(name='🎖️ Multiplier', value='1.00x', inline=True)
        embed.add_field(name='🏆 Level', value='0/8', inline=True)
        embed.add_field(name='💎 Current Win',
                        value=f'{format_gems(self.bet_amount)} gems',
                        inline=True)
        embed.add_field(
            name='👉 Next Win',
            value=f'{format_gems(int(self.bet_amount * 1.43))} gems',
            inline=True)
        embed.set_footer(text=f'Game ID: {interaction.id}')

        view = TowersView(self.user_id)
        await interaction.followup.send(embed=embed, view=view)


@bot.tree.command(name='duel', description='⚔️ Challenge someone to a duel')
@app_commands.describe(opponent='User to duel', amount='Amount to bet')
async def duel(interaction: discord.Interaction, opponent: discord.Member,
               amount: str):
    if not await check_server(interaction):
        return

    # Check if game is disabled
    if is_game_disabled('duel'):
        embed = discord.Embed(
            title='🚫 Game Temporarily Disabled',
            description='This game mode has been temporarily disabled by an administrator.\n\nPlease be patient while we work on improvements!',
            color=0xED4245,
            timestamp=datetime.utcnow())
        embed.set_footer(text='Thank you for your understanding')
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return

    if has_active_withdraw_ticket(interaction.user.id):
        await interaction.response.send_message(
            '❌ You cannot gamble while you have an active withdraw ticket!',
            ephemeral=True)
        return

    # Check if Roblox username is set
    roblox_username = get_roblox_username(interaction.user.id)
    if not roblox_username:
        await interaction.response.send_message(
            '❌ Please set your Roblox username first using `/roblox <username>`',
            ephemeral=True)
        return

    # Check if opponent has Roblox username set
    opponent_roblox = get_roblox_username(opponent.id)
    if not opponent_roblox:
        await interaction.response.send_message(
            f'❌ {opponent.mention} needs to set their Roblox username first!',
            ephemeral=True)
        return

    parsed_amount = parse_amount(amount)

    if parsed_amount is None or parsed_amount <= 0:
        await interaction.response.send_message('❌ Invalid amount!',
                                                ephemeral=True)
        return

    if parsed_amount < MIN_BET:
        await interaction.response.send_message(
            f'❌ Minimum bet is {format_gems(MIN_BET)} gems!', ephemeral=True)
        return

    if parsed_amount > MAX_BET:
        await interaction.response.send_message(
            f'❌ Maximum bet is {format_gems(MAX_BET)} gems!', ephemeral=True)
        return

    if opponent.id == interaction.user.id:
        await interaction.response.send_message('❌ Cannot duel yourself!',
                                                ephemeral=True)
        return

    if opponent.bot:
        await interaction.response.send_message('❌ Cannot duel a bot!',
                                                ephemeral=True)
        return

    user_data = get_user_data(interaction.user.id)
    opponent_data = get_user_data(opponent.id)

    if user_data['balance'] < parsed_amount:
        await interaction.response.send_message(f'❌ Insufficient balance!',
                                                ephemeral=True)
        return

    if opponent_data['balance'] < parsed_amount:
        await interaction.response.send_message(
            f'❌ {opponent.mention} has insufficient balance!', ephemeral=True)
        return

    duel_id = f'{interaction.user.id}_{opponent.id}_{interaction.id}'
    active_duels[duel_id] = {
        'challenger': interaction.user.id,
        'opponent': opponent.id,
        'amount': parsed_amount
    }

    embed = discord.Embed(
        title='⚔️ Duel Challenge!',
        description=
        f'{interaction.user.mention} challenged {opponent.mention} to a duel!',
        color=0xFEE75C,
        timestamp=datetime.utcnow())
    embed.add_field(name='💰 Bet Amount',
                    value=f'{format_gems(parsed_amount)} gems',
                    inline=True)
    embed.add_field(name='🎮 Game', value='Coinflip', inline=True)
    embed.add_field(
        name='⏰ Expires',
        value='<t:' +
        str(int(
            (datetime.utcnow() + timedelta(minutes=2)).timestamp())) + ':R>',
        inline=True)
    embed.set_footer(text='Accept or decline within 2 minutes')

    view = DuelView(duel_id, interaction.user, opponent, parsed_amount)
    await interaction.response.send_message(content=opponent.mention,
                                            embed=embed,
                                            view=view)


class DuelView(discord.ui.View):

    def __init__(self, duel_id, challenger, opponent, amount):
        super().__init__(timeout=120)
        self.duel_id = duel_id
        self.challenger = challenger
        self.opponent = opponent
        self.amount = amount

    @discord.ui.button(label='✅ Accept', style=discord.ButtonStyle.green)
    async def accept_button(self, interaction: discord.Interaction,
                            button: discord.ui.Button):
        if interaction.user.id != self.opponent.id:
            await interaction.response.send_message('❌ Not your duel!',
                                                    ephemeral=True)
            return

        if self.duel_id not in active_duels:
            await interaction.response.send_message('❌ Duel expired!',
                                                    ephemeral=True)
            return

        challenger_data = get_user_data(self.challenger.id)
        opponent_data = get_user_data(self.opponent.id)

        if challenger_data['balance'] < self.amount:
            await interaction.response.send_message(
                f'❌ {self.challenger.mention} insufficient balance!',
                ephemeral=True)
            return

        if opponent_data['balance'] < self.amount:
            await interaction.response.send_message(
                f'❌ You have insufficient balance!', ephemeral=True)
            return

        # Update wagered amounts with role updates
        await increment_wagered(self.challenger.id, self.amount,
                                interaction.guild, self.challenger)
        await increment_wagered(self.opponent.id, self.amount,
                                interaction.guild, self.opponent)

        winner_is_challenger = random.random() < 0.5

        if winner_is_challenger:
            winner = self.challenger
            loser = self.opponent
            await update_balance(self.challenger.id, self.amount,
                                 interaction.guild, self.challenger)
            await update_balance(self.opponent.id, -self.amount,
                                 interaction.guild, self.opponent)
        else:
            winner = self.opponent
            loser = self.challenger
            await update_balance(self.opponent.id, self.amount,
                                 interaction.guild, self.opponent)
            await update_balance(self.challenger.id, -self.amount,
                                 interaction.guild, self.challenger)

        del active_duels[self.duel_id]

        embed = discord.Embed(
            title='⚔️ Duel Complete!',
            description=
            f'The coin has been flipped!\n\n🏆 **{winner.mention}** wins the duel!',
            color=0x57F287,
            timestamp=datetime.utcnow())
        embed.add_field(name='🏆 Winner', value=winner.mention, inline=True)
        embed.add_field(name='💔 Loser', value=loser.mention, inline=True)
        embed.add_field(name='💰 Amount',
                        value=f'{format_gems(self.amount)} gems',
                        inline=True)
        embed.set_footer(text=f'Duel ID: {interaction.message.id}')

        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(embed=embed, view=self)

        await log_game(interaction.guild, winner, 'Duel', self.amount,
                       f'Won vs {loser.name}', self.amount,
                       get_user_data(winner.id)["balance"])
        await log_game(interaction.guild, loser, 'Duel', self.amount,
                       f'Lost vs {winner.name}', -self.amount,
                       get_user_data(loser.id)["balance"])

    @discord.ui.button(label='❌ Decline', style=discord.ButtonStyle.red)
    async def decline_button(self, interaction: discord.Interaction,
                             button: discord.ui.Button):
        if interaction.user.id != self.opponent.id:
            await interaction.response.send_message('❌ Not your duel!',
                                                    ephemeral=True)
            return

        if self.duel_id in active_duels:
            del active_duels[self.duel_id]

        embed = discord.Embed(
            title='⚔️ Duel Declined',
            description=f'{self.opponent.mention} declined the challenge.',
            color=0xED4245,
            timestamp=datetime.utcnow())

        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(embed=embed, view=self)


@bot.tree.command(name='config_cf',
                  description='⚙️ [ADMIN] Configure coinflip win chance')
@app_commands.describe(win_chance='Win chance percentage (0-100)')
async def config_cf(interaction: discord.Interaction, win_chance: float):
    if not await check_server(interaction):
        return

    if not is_admin(interaction.user):
        await interaction.response.send_message(
            '❌ Need administrator permissions!', ephemeral=True)
        return

    if win_chance < 0 or win_chance > 100:
        await interaction.response.send_message('❌ Must be between 0-100!',
                                                ephemeral=True)
        return

    config['cf_win_chance'] = win_chance
    save_config(config)

    embed = discord.Embed(
        title='⚙️ Configuration Updated',
        description=f'Coinflip win chance: **{win_chance}%**',
        color=0x5865F2,
        timestamp=datetime.utcnow())
    embed.set_footer(text=f'By {interaction.user.name}',
                     icon_url=interaction.user.display_avatar.url)

    await interaction.response.send_message(embed=embed, ephemeral=True)
    await log_admin_action(interaction.guild,
                           interaction.user,
                           'Config Update',
                           details={
                               'Setting': 'Coinflip Win Chance',
                               'New Value': f'{win_chance}%'
                           })


@bot.tree.command(name='config',
                  description='⚙️ [ADMIN] Configure mines game limits')
@app_commands.describe(min_mines='Minimum number of mines allowed (1-24)',
                       max_mines='Maximum number of mines allowed (1-24)')
async def config_mines(interaction: discord.Interaction, min_mines: int = None, max_mines: int = None):
    if not await check_server(interaction):
        return

    if not is_admin(interaction.user):
        await interaction.response.send_message(
            '❌ Need administrator permissions!', ephemeral=True)
        return

    # If no parameters provided, show current config
    if min_mines is None and max_mines is None:
        current_min = config.get('mines_min', 1)
        current_max = config.get('mines_max', 24)

        embed = discord.Embed(
            title='⚙️ Mines Configuration',
            description='Current mines game settings:',
            color=0x5865F2,
            timestamp=datetime.utcnow())
        embed.add_field(name='Minimum Mines', value=f'{current_min}', inline=True)
        embed.add_field(name='Maximum Mines', value=f'{current_max}', inline=True)
        embed.set_footer(text='Use /config <min_mines> <max_mines> to update')

        await interaction.response.send_message(embed=embed, ephemeral=True)
        return

    # Validate parameters
    if min_mines is not None and (min_mines < 1 or min_mines > 24):
        await interaction.response.send_message('❌ Minimum mines must be between 1-24!',
                                                ephemeral=True)
        return

    if max_mines is not None and (max_mines < 1 or max_mines > 24):
        await interaction.response.send_message('❌ Maximum mines must be between 1-24!',
                                                ephemeral=True)
        return

    # Get current values for comparison
    current_min = config.get('mines_min', 1)
    current_max = config.get('mines_max', 24)

    # Update only provided values
    new_min = min_mines if min_mines is not None else current_min
    new_max = max_mines if max_mines is not None else current_max

    # Validate that min <= max
    if new_min > new_max:
        await interaction.response.send_message(
            f'❌ Minimum mines ({new_min}) cannot be greater than maximum mines ({new_max})!',
            ephemeral=True)
        return

    # Update config
    config['mines_min'] = new_min
    config['mines_max'] = new_max
    save_config(config)

    embed = discord.Embed(
        title='⚙️ Configuration Updated',
        description=f'Mines limits have been updated!',
        color=0x5865F2,
        timestamp=datetime.utcnow())
    embed.add_field(name='Minimum Mines', value=f'{new_min}', inline=True)
    embed.add_field(name='Maximum Mines', value=f'{new_max}', inline=True)
    embed.set_footer(text=f'By {interaction.user.name}',
                     icon_url=interaction.user.display_avatar.url)

    await interaction.response.send_message(embed=embed, ephemeral=True)
    await log_admin_action(interaction.guild,
                           interaction.user,
                           'Config Update',
                           details={
                               'Setting': 'Mines Limits',
                               'Min Mines': str(new_min),
                               'Max Mines': str(new_max)
                           })


@bot.tree.command(name='addbalance', description='💎 [ADMIN] Add gems to user')
@app_commands.describe(user='User to add balance', amount='Amount to add')
async def addbalance(interaction: discord.Interaction, user: discord.Member,
                     amount: str):
    if not await check_server(interaction):
        return

    if not is_admin(interaction.user):
        await interaction.response.send_message(
            '❌ Need administrator permissions!', ephemeral=True)
        return

    parsed_amount = parse_amount(amount)

    if parsed_amount is None or parsed_amount <= 0:
        await interaction.response.send_message('❌ Invalid amount!',
                                                ephemeral=True)
        return

    # Add balance and track as deposit
    await update_balance(user.id, parsed_amount, interaction.guild, user)
    user_data = get_user_data(user.id)
    user_data['total_deposited'] = user_data.get('total_deposited',
                                                 0) + parsed_amount
    save_data(bank_data)

    new_balance = user_data['balance']

    embed = discord.Embed(title='💎 Balance Added',
                          description=f'Added gems to {user.mention}',
                          color=0x57F287,
                          timestamp=datetime.utcnow())
    embed.add_field(name='User', value=user.mention, inline=True)
    embed.add_field(name='Amount Added',
                    value=f'+{format_gems(parsed_amount)} gems',
                    inline=True)
    embed.add_field(name='New Balance',
                    value=f'{format_gems(new_balance)} gems',
                    inline=False)
    embed.set_thumbnail(url=user.display_avatar.url)
    embed.set_footer(text=f'By {interaction.user.name}',
                     icon_url=interaction.user.display_avatar.url)

    await interaction.response.send_message(embed=embed, ephemeral=True)
    await log_admin_action(
        interaction.guild, interaction.user, 'Add Balance', user, {
            'Amount Added': f'+{format_gems(parsed_amount)} gems',
            'New Balance': f'{format_gems(new_balance)} gems'
        })


@bot.tree.command(name='removebalance',
                  description='💎 [ADMIN] Remove gems from user')
@app_commands.describe(user='User to remove balance',
                       amount='Amount to remove')
async def removebalance(interaction: discord.Interaction, user: discord.Member,
                        amount: str):
    if not await check_server(interaction):
        return

    if not is_admin(interaction.user):
        await interaction.response.send_message(
            '❌ Need administrator permissions!', ephemeral=True)
        return

    parsed_amount = parse_amount(amount)

    if parsed_amount is None or parsed_amount <= 0:
        await interaction.response.send_message('❌ Invalid amount!',
                                                ephemeral=True)
        return

    user_data = get_user_data(user.id)

    if user_data['balance'] < parsed_amount:
        await interaction.response.send_message(
            f'❌ {user.mention} only has {format_gems(user_data["balance"])} gems!',
            ephemeral=True)
        return

    # Remove balance and track as withdrawal
    await update_balance(user.id, -parsed_amount, interaction.guild, user)
    user_data['total_withdrawn'] = user_data.get('total_withdrawn',
                                                 0) + parsed_amount
    save_data(bank_data)

    new_balance = user_data['balance']

    embed = discord.Embed(title='💎 Balance Removed',
                          description=f'Removed gems from {user.mention}',
                          color=0xED4245,
                          timestamp=datetime.utcnow())
    embed.add_field(name='User', value=user.mention, inline=True)
    embed.add_field(name='Amount Removed',
                    value=f'-{format_gems(parsed_amount)} gems',
                    inline=True)
    embed.add_field(name='New Balance',
                    value=f'{format_gems(new_balance)} gems',
                    inline=False)
    embed.set_thumbnail(url=user.display_avatar.url)
    embed.set_footer(text=f'By {interaction.user.name}',
                     icon_url=interaction.user.display_avatar.url)

    await interaction.response.send_message(embed=embed, ephemeral=True)
    await log_admin_action(
        interaction.guild, interaction.user, 'Remove Balance', user, {
            'Amount Removed': f'-{format_gems(parsed_amount)} gems',
            'New Balance': f'{format_gems(new_balance)} gems'
        })


@bot.tree.command(name='depolog',
                  description='📥 [ADMIN] Log a deposit transaction')
@app_commands.describe(user='User who deposited',
                       amount='Amount deposited',
                       note='Optional note')
async def depolog(interaction: discord.Interaction,
                  user: discord.Member,
                  amount: str,
                  note: str = None):
    if not await check_server(interaction):
        return

    if not is_admin(interaction.user):
        await interaction.response.send_message(
            '❌ Need administrator permissions!', ephemeral=True)
        return

    parsed_amount = parse_amount(amount)

    if parsed_amount is None or parsed_amount <= 0:
        await interaction.response.send_message('❌ Invalid amount!',
                                                ephemeral=True)
        return

    log_channel = interaction.guild.get_channel(DEPOSIT_LOG_CHANNEL)
    if not log_channel:
        await interaction.response.send_message(
            '❌ Deposit log channel not found!', ephemeral=True)
        return

    await update_balance(user.id, parsed_amount, interaction.guild, user)
    user_data = get_user_data(user.id)
    user_data['total_deposited'] = user_data.get('total_deposited',
                                                 0) + parsed_amount
    save_data(bank_data)

    new_balance = user_data['balance']

    embed = discord.Embed(
        title='New Deposit',
        description=
        f'{user.mention} just deposited **{format_gems(parsed_amount)} gems** to their balance!',
        color=0x5865F2)
    embed.set_footer(text="Goodluck gambling!")

    await log_channel.send(embed=embed)

    confirm_embed = discord.Embed(
        title='✅ Deposit Logged',
        description=f'Successfully logged deposit for {user.mention}',
        color=0x57F287,
        timestamp=datetime.utcnow())
    confirm_embed.add_field(name='Amount',
                            value=f'+{format_gems(parsed_amount)} gems',
                            inline=True)
    confirm_embed.add_field(name='New Balance',
                            value=f'{format_gems(new_balance)} gems',
                            inline=True)
    confirm_embed.add_field(name='Channel',
                            value=log_channel.mention,
                            inline=True)

    await interaction.response.send_message(embed=confirm_embed,
                                            ephemeral=True)


@bot.tree.command(name='withdrawlog',
                  description='📤 [ADMIN] Log a withdrawal transaction')
@app_commands.describe(user='User who withdrew',
                       amount='Amount withdrawn',
                       note='Optional note')
async def withdrawlog(interaction: discord.Interaction,
                      user: discord.Member,
                      amount: str,
                      note: str = None):
    if not await check_server(interaction):
        return

    if not is_admin(interaction.user):
        await interaction.response.send_message(
            '❌ Need administrator permissions!', ephemeral=True)
        return

    parsed_amount = parse_amount(amount)

    if parsed_amount is None or parsed_amount <= 0:
        await interaction.response.send_message('❌ Invalid amount!',
                                                ephemeral=True)
        return

    user_data = get_user_data(user.id)

    log_channel = interaction.guild.get_channel(WITHDRAW_LOG_CHANNEL)
    if not log_channel:
        await interaction.response.send_message(
            '❌ Withdraw log channel not found!', ephemeral=True)
        return

    user_data['total_withdrawn'] = user_data.get('total_withdrawn',
                                                 0) + parsed_amount
    save_data(bank_data)

    current_balance = user_data['balance']

    embed = discord.Embed(
        title='New Withdraw',
        description=
        f'{user.mention} just claimed **{format_gems(parsed_amount)} gems** to their mailbox! 💎',
        color=0x5865F2)
    embed.set_footer(text='Auto Gems | gg/autogems')

    await log_channel.send(embed=embed)

    confirm_embed = discord.Embed(
        title='✅ Withdrawal Logged',
        description=f'Successfully logged withdrawal for {user.mention}',
        color=0xED4245,
        timestamp=datetime.utcnow())
    confirm_embed.add_field(name='Amount',
                            value=f'{format_gems(parsed_amount)} gems',
                            inline=True)
    confirm_embed.add_field(name='Current Balance',
                            value=f'{format_gems(current_balance)} gems',
                            inline=True)
    confirm_embed.add_field(name='Channel',
                            value=log_channel.mention,
                            inline=True)

    await interaction.response.send_message(embed=confirm_embed,
                                            ephemeral=True)


@bot.tree.command(name='resetdata',
                  description='🔄 [ADMIN] Reset all user data to default')
@app_commands.describe(user='User to reset data for')
async def resetdata(interaction: discord.Interaction, user: discord.Member):
    if not await check_server(interaction):
        return

    if not is_admin(interaction.user):
        await interaction.response.send_message(
            '❌ Need administrator permissions!', ephemeral=True)
        return

    user_id = str(user.id)

    # Reset user data to defaults
    bank_data[user_id] = {
        'balance': 0,
        'total_wagered': 0,
        'last_interest': None,
        'total_deposited': 0,
        'total_withdrawn': 0
    }
    save_data(bank_data)

    # Remove all interest roles
    all_interest_role_ids = {
        info['role_id']
        for info in INTEREST_ROLES.values() if info['role_id'] is not None
    }
    interest_roles_to_remove = [
        role for role in user.roles if role.id in all_interest_role_ids
    ]

    # Remove all balance roles
    all_balance_role_ids = set(BALANCE_ROLES.values())
    balance_roles_to_remove = [
        role for role in user.roles if role.id in all_balance_role_ids
    ]

    # Remove old roles
    roles_to_remove = interest_roles_to_remove + balance_roles_to_remove
    if roles_to_remove:
        await user.remove_roles(*roles_to_remove, reason='Data reset by admin')

    # Add starter balance role (role for 0+ balance)
    starter_role_id = BALANCE_ROLES[0]
    starter_role = interaction.guild.get_role(starter_role_id)
    if starter_role and starter_role not in user.roles:
        await user.add_roles(starter_role,
                             reason='Data reset - starter role assigned')

    embed = discord.Embed(
        title='🔄 User Data Reset',
        description=f'Successfully reset all data for {user.mention}',
        color=0x5865F2,
        timestamp=datetime.utcnow())
    embed.add_field(name='User', value=user.mention, inline=True)
    embed.add_field(name='Balance', value='0 gems', inline=True)
    embed.add_field(name='Total Wagered', value='0 gems', inline=True)
    embed.add_field(
        name='Roles Reset',
        value=f'{len(roles_to_remove)} removed, starter role added',
        inline=False)
    embed.set_thumbnail(url=user.display_avatar.url)
    embed.set_footer(text=f'By {interaction.user.name}',
                     icon_url=interaction.user.display_avatar.url)

    await interaction.response.send_message(embed=embed, ephemeral=True)
    await log_admin_action(
        interaction.guild, interaction.user, 'Reset User Data', user, {
            'Data Reset': 'All user data cleared',
            'Roles': f'{len(roles_to_remove)} removed, starter role added'
        })


@bot.tree.command(name='leaderboard',
                  description='🏆 [ADMIN] View top 10 users by balance')
async def leaderboard(interaction: discord.Interaction):
    if not await check_server(interaction):
        return

    if not is_admin(interaction.user):
        await interaction.response.send_message(
            '❌ Need administrator permissions!', ephemeral=True)
        return

    # Get all users with balances and sort by balance
    users_with_balance = []

    for user_id, user_data in bank_data.items():
        balance = user_data.get('balance', 0)
        if balance > 0:
            try:
                member = interaction.guild.get_member(int(user_id))
                if member and not member.bot:
                    users_with_balance.append({
                        'user_id': user_id,
                        'member': member,
                        'balance': balance
                    })
            except:
                pass

    # Sort by balance (highest first)
    users_with_balance.sort(key=lambda x: x['balance'], reverse=True)

    # Get top 10
    top_10 = users_with_balance[:10]

    if not top_10:
        await interaction.response.send_message(
            '❌ No users with balance found!', ephemeral=True)
        return

    embed = discord.Embed(title='🏆 Top 10 Richest Users',
                          description='Users with the highest gem balances',
                          color=0xFEE75C,
                          timestamp=datetime.utcnow())

    medals = ['🥇', '🥈', '🥉', '4️⃣', '5️⃣', '6️⃣', '7️⃣', '8️⃣', '9️⃣', '🔟']

    leaderboard_text = ''
    for idx, user_info in enumerate(top_10):
        medal = medals[idx]
        member = user_info['member']
        balance = user_info['balance']
        leaderboard_text += f'{medal} **{member.name}**\n💎 {format_gems(balance)} gems\n\n'

    embed.description = leaderboard_text
    embed.set_footer(text=f'Requested by {interaction.user.name}',
                     icon_url=interaction.user.display_avatar.url)

    await interaction.response.send_message(embed=embed, ephemeral=True)


@bot.tree.command(name='gift', description='🎁 Gift gems to another user')
@app_commands.describe(user='User to gift gems to', amount='Amount to gift')
async def gift(interaction: discord.Interaction, user: discord.Member,
               amount: str):
    if not await check_server(interaction):
        return

    # Check if Roblox username is set
    roblox_username = get_roblox_username(interaction.user.id)
    if not roblox_username:
        await interaction.response.send_message(
            '❌ Please set your Roblox username first using `/roblox <username>`',
            ephemeral=True)
        return

    # Check if recipient has Roblox username set
    recipient_roblox = get_roblox_username(user.id)
    if not recipient_roblox:
        await interaction.response.send_message(
            f'❌ {user.mention} needs to set their Roblox username first!',
            ephemeral=True)
        return

    parsed_amount = parse_amount(amount)

    if parsed_amount is None or parsed_amount <= 0:
        await interaction.response.send_message('❌ Invalid amount!',
                                                ephemeral=True)
        return

    if user.id == interaction.user.id:
        await interaction.response.send_message(
            '❌ You cannot gift gems to yourself!', ephemeral=True)
        return

    if user.bot:
        await interaction.response.send_message(
            '❌ You cannot gift gems to a bot!', ephemeral=True)
        return

    sender_data = get_user_data(interaction.user.id)

    if sender_data['balance'] < parsed_amount:
        await interaction.response.send_message(
            f'❌ Insufficient balance! You have {format_gems(sender_data["balance"])} gems.',
            ephemeral=True)
        return

    # Transfer gems
    await update_balance(interaction.user.id, -parsed_amount,
                         interaction.guild, interaction.user)
    await update_balance(user.id, parsed_amount, interaction.guild, user)

    await interaction.response.send_message(
        f'{interaction.user.mention} gifted **{format_gems(parsed_amount)} gems** 💎 to {user.mention} ! 🔥'
    )

    # Log the gift transaction
    sender_new_balance = get_user_data(interaction.user.id)['balance']
    recipient_new_balance = get_user_data(user.id)['balance']

    log_embed = discord.Embed(title=f'🎁 Gift Transaction',
                              color=0xFEE75C,
                              timestamp=datetime.utcnow())
    log_embed.add_field(name='From',
                        value=interaction.user.mention,
                        inline=True)
    log_embed.add_field(name='To', value=user.mention, inline=True)
    log_embed.add_field(name='Amount',
                        value=f'{format_gems(parsed_amount)} gems',
                        inline=True)
    log_embed.add_field(name='Sender Balance',
                        value=f'{format_gems(sender_new_balance)} gems',
                        inline=True)
    log_embed.add_field(name='Recipient Balance',
                        value=f'{format_gems(recipient_new_balance)} gems',
                        inline=True)
    log_embed.set_footer(text=f'From: {interaction.user.name}',
                         icon_url=interaction.user.display_avatar.url)

    try:
        log_channel = interaction.guild.get_channel(LOG_CHANNEL)
        if log_channel:
            await log_channel.send(embed=log_embed)
    except:
        pass


@bot.tree.command(name='setup_bank',
                  description='🏦 [ADMIN] Setup bank interface')
async def setup_bank(interaction: discord.Interaction):
    if not await check_server(interaction):
        return

    if not is_admin(interaction.user):
        await interaction.response.send_message(
            '❌ Need administrator permissions!', ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)

    embed = discord.Embed(
        title='Welcome to the bank! 💎',
        description=
        'Here you can deposit gems directly from **Pet Simulator 99**, or check your balance!\n\nGems won from giveaways will be automatically deposited here if it says so in the giveaway.\n\n**⚠️ Remember to set your Roblox username with `/roblox` before playing games!**',
        color=0x5865F2,
        timestamp=datetime.utcnow())
    embed.add_field(name='📊 Daily Interest',
                    value='Starting at 0.05% (increases with wagering)',
                    inline=True)
    embed.add_field(name='🎮 Max Bet',
                    value=f'{format_gems(MAX_BET)} gems',
                    inline=True)
    embed.add_field(name='💡 Tip',
                    value='*The more you gamble, the more interest you earn!*',
                    inline=False)

    view = BankView()
    await interaction.channel.send(embed=embed, view=view)

    await interaction.followup.send('✅ Bank setup complete!', ephemeral=True)


@bot.tree.command(name='chatrewardsstart',
                  description='💬 [ADMIN] Start chat rewards system')
async def chatrewardsstart(interaction: discord.Interaction):
    global chat_rewards_enabled, next_chat_reward_time

    if not await check_server(interaction):
        return

    if not is_admin(interaction.user):
        await interaction.response.send_message(
            '❌ Need administrator permissions!', ephemeral=True)
        return

    if chat_rewards_enabled:
        await interaction.response.send_message(
            '❌ Chat rewards are already running!', ephemeral=True)
        return

    chat_rewards_enabled = True
    chat_rewards_data['enabled'] = True

    # Set next roll time if not set
    if not next_chat_reward_time:
        next_chat_reward_time = datetime.now(
            timezone.utc) + timedelta(seconds=CHAT_REWARD_INTERVAL)
        chat_rewards_data['next_roll_time'] = next_chat_reward_time.isoformat()

    save_chat_rewards(chat_rewards_data)

    # Update the panel
    await create_chat_rewards_panel()

    embed = discord.Embed(title='✅ Chat Rewards Started',
                          description='Chat rewards system has been enabled!',
                          color=0x57F287,
                          timestamp=datetime.utcnow())
    embed.set_footer(text=f'By {interaction.user.name}',
                     icon_url=interaction.user.display_avatar.url)

    await interaction.response.send_message(embed=embed, ephemeral=True)
    await log_admin_action(interaction.guild,
                           interaction.user,
                           'Chat Rewards',
                           details={'Action': 'Started'})


@bot.tree.command(name='chatrewardsstop',
                  description='💬 [ADMIN] Stop chat rewards system')
async def chatrewardsstop(interaction: discord.Interaction):
    global chat_rewards_enabled

    if not await check_server(interaction):
        return

    if not is_admin(interaction.user):
        await interaction.response.send_message(
            '❌ Need administrator permissions!', ephemeral=True)
        return

    if not chat_rewards_enabled:
        await interaction.response.send_message(
            '❌ Chat rewards are already stopped!', ephemeral=True)
        return

    chat_rewards_enabled = False
    chat_rewards_data['enabled'] = False
    save_chat_rewards(chat_rewards_data)

    embed = discord.Embed(title='🛑 Chat Rewards Stopped',
                          description='Chat rewards system has been disabled!',
                          color=0xED4245,
                          timestamp=datetime.utcnow())
    embed.set_footer(text=f'By {interaction.user.name}',
                     icon_url=interaction.user.display_avatar.url)

    await interaction.response.send_message(embed=embed, ephemeral=True)
    await log_admin_action(interaction.guild,
                           interaction.user,
                           'Chat Rewards',
                           details={'Action': 'Stopped'})


@bot.tree.command(name='close', description='🔒 Close the current ticket')
async def close_ticket(interaction: discord.Interaction):
    if not await check_server(interaction):
        return

    if not interaction.user.guild_permissions.manage_channels:
        await interaction.response.send_message(
            '❌ You need manage channels permission!', ephemeral=True)
        return

    channel = interaction.channel

    if not (channel.name.startswith('deposit-')
            or channel.name.startswith('withdraw-')):
        await interaction.response.send_message(
            '❌ This is not a ticket channel!', ephemeral=True)
        return

    await interaction.response.send_message(
        '🔒 Closing ticket and saving transcript...')

    transcript_channel = interaction.guild.get_channel(TRANSCRIPT_CHANNEL)
    if transcript_channel:
        messages = []
        async for message in channel.history(limit=100, oldest_first=True):
            timestamp = message.created_at.strftime('%d/%m/%Y %H:%M:%S')
            content = message.content if message.content else '[No text content]'
            messages.append(f'[{timestamp}] {message.author}: {content}')

        transcript_text = '\n'.join(messages)
        file = discord.File(io.BytesIO(transcript_text.encode()),
                            filename=f'transcript-{channel.name}.txt')

        embed = discord.Embed(
            title='📄 Ticket Transcript',
            description=
            f'**Channel:** {channel.name}\n**Closed by:** {interaction.user.mention}',
            color=0x5865F2,
            timestamp=datetime.utcnow())

        await transcript_channel.send(embed=embed, file=file)

    # Remove from active tickets
    ticket_type = 'deposit' if channel.name.startswith(
        'deposit-') else 'withdraw'
    for user_id, tickets in list(active_tickets.items()):
        if ticket_type in tickets and tickets[ticket_type] == channel.id:
            del active_tickets[user_id][ticket_type]
            if not active_tickets[user_id]:
                del active_tickets[user_id]
            break

    await asyncio.sleep(2)
    await channel.delete()


@bot.tree.command(name='disablegame', description='🚫 [ADMIN] Disable a game mode')
@app_commands.describe(game='Game to disable (coinflip/mines/towers/duel)')
async def disablegame(interaction: discord.Interaction, game: str):
    if not await check_server(interaction):
        return

    if not is_admin(interaction.user):
        await interaction.response.send_message(
            '❌ Need administrator permissions!', ephemeral=True)
        return

    game = game.lower()
    valid_games = ['coinflip', 'mines', 'towers', 'duel']

    if game not in valid_games:
        await interaction.response.send_message(
            f'❌ Invalid game! Choose from: {", ".join(valid_games)}',
            ephemeral=True)
        return

    disabled_games = config.get('disabled_games', [])

    if game in [g.lower() for g in disabled_games]:
        await interaction.response.send_message(
            f'❌ **{game.capitalize()}** is already disabled!',
            ephemeral=True)
        return

    disabled_games.append(game)
    config['disabled_games'] = disabled_games
    save_config(config)

    embed = discord.Embed(
        title='🚫 Game Disabled',
        description=f'**{game.capitalize()}** has been disabled by an administrator.',
        color=0xED4245,
        timestamp=datetime.utcnow())
    embed.add_field(name='Game', value=game.capitalize(), inline=True)
    embed.add_field(name='Disabled By', value=interaction.user.mention, inline=True)
    embed.set_footer(text=f'Players will see a disabled message when they try to use /{game}')

    await interaction.response.send_message(embed=embed, ephemeral=True)
    await log_admin_action(interaction.guild, interaction.user, 'Game Disabled',
                           details={'Game': game.capitalize()})


@bot.tree.command(name='enablegame', description='✅ [ADMIN] Enable a game mode')
@app_commands.describe(game='Game to enable (coinflip/mines/towers/duel)')
async def enablegame(interaction: discord.Interaction, game: str):
    if not await check_server(interaction):
        return

    if not is_admin(interaction.user):
        await interaction.response.send_message(
            '❌ Need administrator permissions!', ephemeral=True)
        return

    game = game.lower()
    valid_games = ['coinflip', 'mines', 'towers', 'duel']

    if game not in valid_games:
        await interaction.response.send_message(
            f'❌ Invalid game! Choose from: {", ".join(valid_games)}',
            ephemeral=True)
        return

    disabled_games = config.get('disabled_games', [])

    if game not in [g.lower() for g in disabled_games]:
        await interaction.response.send_message(
            f'❌ **{game.capitalize()}** is not disabled!',
            ephemeral=True)
        return

    disabled_games = [g for g in disabled_games if g.lower() != game]
    config['disabled_games'] = disabled_games
    save_config(config)

    embed = discord.Embed(
        title='✅ Game Enabled',
        description=f'**{game.capitalize()}** has been enabled by an administrator.',
        color=0x57F287,
        timestamp=datetime.utcnow())
    embed.add_field(name='Game', value=game.capitalize(), inline=True)
    embed.add_field(name='Enabled By', value=interaction.user.mention, inline=True)
    embed.set_footer(text=f'Players can now use /{game} again')

    await interaction.response.send_message(embed=embed, ephemeral=True)
    await log_admin_action(interaction.guild, interaction.user, 'Game Enabled',
                           details={'Game': game.capitalize()})


@bot.tree.command(name='disableinviterewards', description='🚫 [ADMIN] Disable invite rewards')
async def disableinviterewards(interaction: discord.Interaction):
    if not await check_server(interaction):
        return

    if not is_admin(interaction.user):
        await interaction.response.send_message(
            '❌ Need administrator permissions!', ephemeral=True)
        return

    if not config.get('invite_rewards_enabled', True):
        await interaction.response.send_message(
            '❌ Invite rewards are already disabled!',
            ephemeral=True)
        return

    config['invite_rewards_enabled'] = False
    save_config(config)

    embed = discord.Embed(
        title='🚫 Invite Rewards Disabled',
        description='Invite rewards have been disabled by an administrator.\n\nNew members will no longer receive gems for invites.',
        color=0xED4245,
        timestamp=datetime.utcnow())
    embed.add_field(name='Disabled By', value=interaction.user.mention, inline=True)
    embed.set_footer(text='No invites or gems will be awarded until re-enabled')

    await interaction.response.send_message(embed=embed, ephemeral=True)
    await log_admin_action(interaction.guild, interaction.user, 'Invite Rewards Disabled',
                           details={'Status': 'Disabled'})


@bot.tree.command(name='enableinviterewards', description='✅ [ADMIN] Enable invite rewards')
async def enableinviterewards(interaction: discord.Interaction):
    if not await check_server(interaction):
        return

    if not is_admin(interaction.user):
        await interaction.response.send_message(
            '❌ Need administrator permissions!', ephemeral=True)
        return

    if config.get('invite_rewards_enabled', True):
        await interaction.response.send_message(
            '❌ Invite rewards are already enabled!',
            ephemeral=True)
        return

    config['invite_rewards_enabled'] = True
    save_config(config)

    embed = discord.Embed(
        title='✅ Invite Rewards Enabled',
        description='Invite rewards have been enabled by an administrator.\n\nNew members will now receive gems for invites!',
        color=0x57F287,
        timestamp=datetime.utcnow())
    embed.add_field(name='Enabled By', value=interaction.user.mention, inline=True)
    embed.set_footer(text='Invites will now award gems to both parties')

    await interaction.response.send_message(embed=embed, ephemeral=True)
    await log_admin_action(interaction.guild, interaction.user, 'Invite Rewards Enabled',
                           details={'Status': 'Enabled'})


async def sync_all_user_roles():
    """Sync all user roles on startup - slowly to avoid rate limits"""
    await bot.wait_until_ready()

    print('\n🔄 Starting role sync for all users...')

    guild = bot.get_guild(ALLOWED_SERVER_ID)
    if not guild:
        print('❌ Could not find guild for role sync')
        return

    log_channel = guild.get_channel(LOG_CHANNEL)
    synced_count = 0
    error_count = 0

    # Get all members
    await guild.chunk()
    members = [m for m in guild.members if not m.bot]

    print(f'📊 Found {len(members)} non-bot members to sync')

    for member in members:
        try:
            user_id = str(member.id)
            user_data = get_user_data(member.id)

            # Update balance role
            await update_balance_role(member, user_data['balance'])

            # Update interest role
            await update_interest_role(member, user_data['total_wagered'])

            synced_count += 1

            # Rate limiting - wait 1 second between each user to avoid hitting Discord limits
            await asyncio.sleep(1)

        except Exception as e:
            error_count += 1
            print(f'❌ Error syncing roles for {member.name}: {e}')
            continue

    # Log completion
    if log_channel:
        embed = discord.Embed(
            title='🔄 Role Sync Complete',
            description=f'Successfully synced roles for all users on startup',
            color=0x57F287,
            timestamp=datetime.utcnow())
        embed.add_field(name='✅ Synced',
                        value=f'{synced_count} users',
                        inline=True)
        embed.add_field(name='❌ Errors',
                        value=f'{error_count} users',
                        inline=True)
        embed.set_footer(text='Startup Role Sync')

        try:
            await log_channel.send(embed=embed)
        except:
            pass

    print(f'✅ Role sync complete: {synced_count} synced, {error_count} errors')


@bot.event
async def on_ready():
    print(f'✅ {bot.user} is online!')
    print(f'🔗 Connected to {len(bot.guilds)} guild(s)')

    print('\n🔄 Syncing commands...')

    # Get all commands before syncing
    commands = bot.tree.get_commands()
    print(f'📋 Found {len(commands)} commands to sync:')
    for cmd in commands:
        print(f'   • /{cmd.name} - {cmd.description}')

    # Try guild sync first (instant), fallback to global sync
    try:
        guild = discord.Object(id=ALLOWED_SERVER_ID)
        bot.tree.copy_global_to(guild=guild)
        synced = await bot.tree.sync(guild=guild)
        print(
            f'\n✅ Successfully synced {len(synced)} commands to guild {ALLOWED_SERVER_ID}!'
        )
        print('⚡ Commands are now available instantly in your server!')
    except discord.errors.Forbidden:
        print(
            f'\n⚠️ No permission to sync to guild {ALLOWED_SERVER_ID}, using global sync instead...'
        )
        synced = await bot.tree.sync()
        print(f'✅ Successfully synced {len(synced)} commands globally!')
        print('⏳ Note: Global sync can take up to 1 hour to appear in Discord')
    except Exception as e:
        print(f'❌ Error during command sync: {e}')
        print('🔄 Attempting global sync as fallback...')
        synced = await bot.tree.sync()
        print(f'✅ Successfully synced {len(synced)} commands globally!')

    print(f'📊 Loaded {len(bank_data)} accounts')
    print(f'🎮 Loaded {len(roblox_data)} Roblox usernames')
    print(f'🎁 Loaded {len(invite_data)} invite trackers\n')

    for guild in bot.guilds:
        try:
            invites = await guild.invites()
            invite_cache[guild.id] = {
                invite.code: invite.uses
                for invite in invites
            }
        except:
            pass

    bot.loop.create_task(daily_interest_task())
    bot.loop.create_task(chat_rewards_task())


@bot.event
async def on_message(message):
    # Ignore bot messages
    if message.author.bot:
        return

    # Check if message is in eligible chat reward channels
    if message.channel.id in CHAT_REWARD_CHANNELS:
        # Add user to participants
        chat_participants.add(message.author.id)


@bot.event
async def on_invite_create(invite):
    if invite.guild.id not in invite_cache:
        invite_cache[invite.guild.id] = {}
    invite_cache[invite.guild.id][invite.code] = invite.uses


@bot.event
async def on_invite_delete(invite):
    if invite.guild.id in invite_cache and invite.code in invite_cache[
            invite.guild.id]:
        del invite_cache[invite.guild.id][invite.code]


@bot.event
async def on_member_join(member):
    try:
        guild = member.guild
        invites_before = invite_cache.get(guild.id, {})

        # Fetch current invites with retry logic
        invites_after = {}
        max_retries = 3
        for attempt in range(max_retries):
            try:
                invites = await guild.invites()
                invites_after = {
                    invite.code: invite.uses
                    for invite in invites
                }
                break
            except Exception as fetch_error:
                if attempt == max_retries - 1:
                    print(
                        f'❌ Failed to fetch invites after {max_retries} attempts: {fetch_error}'
                    )
                    return
                await asyncio.sleep(1)

        # Update cache
        invite_cache[guild.id] = invites_after

        # Find the inviter
        inviter = None
        used_code = None

        # Check for increased invite uses
        for code, uses_after in invites_after.items():
            uses_before = invites_before.get(code, 0)
            if uses_after > uses_before:
                try:
                    invite_obj = await bot.fetch_invite(code)
                    inviter = invite_obj.inviter
                    used_code = code
                    print(
                        f'📋 Invite detected: Code {code} used by {inviter.name if inviter else "Unknown"}'
                    )
                    break
                except Exception as invite_error:
                    print(f'⚠️ Error fetching invite {code}: {invite_error}')
                    continue

        # Check if this is a rejoin
        member_id = str(member.id)
        guild_id = str(guild.id)

        # Initialize guild history if needed
        if guild_id not in member_history:
            member_history[guild_id] = {}

        is_rejoin = member_id in member_history[guild_id]

        # Track this member's join
        member_history[guild_id][member_id] = {
            'joined_at': datetime.utcnow().isoformat(),
            'username': str(member)
        }
        save_member_history(member_history)

        # Track inviter for later reward - only if NOT a rejoin
        if inviter and not inviter.bot:
            inviter_member = guild.get_member(inviter.id)

            if inviter_member:
                if is_rejoin:
                    # BLOCK REWARDS FOR RETURNING MEMBERS - Do NOT create pending reward
                    # Clear any existing pending reward
                    if member_id in pending_invite_rewards:
                        del pending_invite_rewards[member_id]
                    print(
                        f'🚫 {member.name} is a RETURNING member - NO REWARD will be given to inviter {inviter.name}'
                    )
                else:
                    # Check if account is at least 30 days old
                    account_age = (datetime.utcnow() - member.created_at.replace(tzinfo=None)).total_seconds()
                    if account_age < 2592000:  # 30 days in seconds
                        print(
                            f'🚫 {member.name} account is less than 30 days old ({account_age / 86400:.1f} days) - NO REWARD will be given to inviter {inviter.name}'
                        )
                    else:
                        # Store pending reward - will be processed when member gets the role
                        pending_invite_rewards[member_id] = {
                            'inviter_id': str(inviter.id),
                            'invite_code': used_code,
                            'joined_at': datetime.utcnow().isoformat()
                        }
                        print(
                            f'⏰ Pending reward: {member.name} invited by {inviter.name} - waiting for member to receive role'
                        )
            else:
                print(f'⚠️ Inviter member object not found in guild')
        else:
            if inviter and inviter.bot:
                print(f'🤖 Bot invite detected, skipping tracking')
            else:
                print(f'❓ Could not determine inviter for {member.name}')
    except Exception as e:
        print(f'❌ Error tracking invite: {type(e).__name__}: {e}')
        import traceback
        traceback.print_exc()


@bot.event
async def on_member_remove(member):
    """Clean up pending invite rewards when a member leaves"""
    try:
        member_id = str(member.id)

        # Remove any pending invite reward for this member
        if member_id in pending_invite_rewards:
            inviter_id = pending_invite_rewards[member_id]['inviter_id']
            del pending_invite_rewards[member_id]
            print(
                f'👋 {member.name} left before getting the role - Cleared pending reward from inviter {inviter_id}'
            )
    except Exception as e:
        print(f'❌ Error handling member removal: {type(e).__name__}: {e}')


@bot.event
async def on_member_update(before, after):
    """Detect when a member receives the reward role and process invite reward"""
    try:
        # Check if member gained the reward role
        before_has_role = any(role.id == INVITE_REWARD_ROLE
                              for role in before.roles)
        after_has_role = any(role.id == INVITE_REWARD_ROLE
                             for role in after.roles)

        # Member just received the role
        if not before_has_role and after_has_role:
            # Check if invite rewards are enabled
            if not config.get('invite_rewards_enabled', True):
                print(f'⚠️ Invite rewards are disabled - Skipping reward for {after.name}')
                return

            member_id = str(after.id)

            # Check if there's a pending invite reward for this member
            if member_id in pending_invite_rewards:
                pending_data = pending_invite_rewards[member_id]
                inviter_id = pending_data['inviter_id']
                invite_code = pending_data.get('invite_code')
                joined_at_str = pending_data.get('joined_at')

                # Verify the member joined recently (within 1 day) to prevent abuse
                if joined_at_str:
                    joined_at = datetime.fromisoformat(joined_at_str)
                    time_since_join = (datetime.utcnow() -
                                       joined_at).total_seconds()
                    if time_since_join > 86400:  # 1 day in seconds
                        print(
                            f'⚠️ {after.name} joined more than 1 day ago - NO REWARD for old member getting role'
                        )
                        del pending_invite_rewards[member_id]
                        return

                guild = after.guild
                inviter = guild.get_member(int(inviter_id))

                if not inviter:
                    print(
                        f'⚠️ Inviter {inviter_id} not found in guild, cannot process reward'
                    )
                    del pending_invite_rewards[member_id]
                    return

                current_time = datetime.utcnow()

                # Check for duplicate/cooldown (prevent spamming within 5 seconds)
                if inviter_id in invite_reward_cooldown:
                    last_reward_time = invite_reward_cooldown[inviter_id]
                    time_diff = (current_time -
                                 last_reward_time).total_seconds()
                    if time_diff < 5:
                        print(
                            f'⏳ Cooldown active for {inviter.name} ({time_diff:.1f}s < 5s)'
                        )
                        return

                # Initialize invite data if needed
                if inviter_id not in invite_data:
                    invite_data[inviter_id] = {
                        'total_invites': 0,
                        'total_earned': 0,
                        'last_invite_time': None,
                        'rewarded_members': []
                    }

                # Track rewarded member to prevent duplicate rewards
                rewarded_members = invite_data[inviter_id].get(
                    'rewarded_members', [])

                if member_id in rewarded_members:
                    print(
                        f'⚠️ Duplicate reward prevented: {after.name} already rewarded to {inviter.name}'
                    )
                    del pending_invite_rewards[member_id]
                    return

                # Update invite data
                invite_data[inviter_id]['total_invites'] += 1
                invite_data[inviter_id]['total_earned'] += INVITE_REWARD_AMOUNT
                invite_data[inviter_id][
                    'last_invite_time'] = current_time.isoformat()

                if 'rewarded_members' not in invite_data[inviter_id]:
                    invite_data[inviter_id]['rewarded_members'] = []
                invite_data[inviter_id]['rewarded_members'].append(member_id)

                # Keep only last 100 rewarded members to prevent file bloat
                if len(invite_data[inviter_id]['rewarded_members']) > 100:
                    invite_data[inviter_id]['rewarded_members'] = invite_data[
                        inviter_id]['rewarded_members'][-100:]

                save_invites(invite_data)

                # Update cooldown tracker
                invite_reward_cooldown[inviter_id] = current_time

                # Award the gems to inviter
                await update_balance(int(inviter_id), INVITE_REWARD_AMOUNT,
                                     guild, inviter)

                # Award the gems to invited member
                await update_balance(int(member_id), INVITE_REWARD_AMOUNT,
                                     guild, after)

                # Send reward notification
                reward_channel = guild.get_channel(INVITE_REWARD_CHANNEL)
                if reward_channel:
                    embed = discord.Embed(
                        title='🎁 Invite Reward!',
                        description=
                        f'{inviter.mention} and {after.mention} have each been rewarded **{format_gems(INVITE_REWARD_AMOUNT)} gems**!\n\n{inviter.mention} invited {after.mention} to the server!',
                        color=0x57F287,
                        timestamp=current_time)
                    embed.add_field(
                        name='📊 Total Invites',
                        value=f'{invite_data[inviter_id]["total_invites"]}',
                        inline=True)
                    embed.add_field(
                        name='💎 Total Earned',
                        value=
                        f'{format_gems(invite_data[inviter_id]["total_earned"])} gems',
                        inline=True)
                    embed.set_thumbnail(url=inviter.display_avatar.url)
                    embed.set_footer(text=f'Invite Code: {invite_code}'
                                     if invite_code else 'Invite tracked')
                    await reward_channel.send(embed=embed)

                print(
                    f'✅ Invite reward processed: {inviter.name} earned {format_gems(INVITE_REWARD_AMOUNT)} gems for inviting {after.name} (Total: {invite_data[inviter_id]["total_invites"]} invites)'
                )

                # Remove from pending rewards
                del pending_invite_rewards[member_id]

    except Exception as e:
        print(
            f'❌ Error processing invite reward on role update: {type(e).__name__}: {e}'
        )
        import traceback
        traceback.print_exc()


async def create_chat_rewards_panel():
    """Create or update the chat rewards panel"""
    global chat_reward_panel_message, next_chat_reward_time

    try:
        guild = bot.get_guild(ALLOWED_SERVER_ID)
        if not guild:
            return

        panel_channel = guild.get_channel(CHAT_REWARD_PANEL_CHANNEL)
        if not panel_channel:
            print(f'❌ Chat reward panel channel not found')
            return

        # Calculate timestamp for Discord timestamp format (must use UTC timezone-aware datetime)
        if next_chat_reward_time:
            # Ensure we have a timezone-aware datetime
            if next_chat_reward_time.tzinfo is None:
                # Assume it's UTC if naive
                aware_time = next_chat_reward_time.replace(tzinfo=timezone.utc)
            else:
                aware_time = next_chat_reward_time
            timestamp = int(aware_time.timestamp())
        else:
            timestamp = int(
                (datetime.now(timezone.utc) +
                 timedelta(seconds=CHAT_REWARD_INTERVAL)).timestamp())

        # Create embed
        embed = discord.Embed(
            title='💬 Chat Rewards',
            description=
            f'Chat in the eligible channels to enter the next draw!\n\n**{CHAT_REWARD_WINNERS} random winners** will receive **{format_gems(CHAT_REWARD_AMOUNT)} gems** each!',
            color=0x5865F2,
            timestamp=datetime.utcnow())

        embed.add_field(name='⏰ Next Draw',
                        value=f'<t:{timestamp}:R>',
                        inline=False)

        embed.add_field(name='📊 Participants',
                        value=f'**{len(chat_participants)}** users entered',
                        inline=True)

        embed.add_field(
            name='💎 Prize Pool',
            value=
            f'**{format_gems(CHAT_REWARD_AMOUNT * CHAT_REWARD_WINNERS)} gems**',
            inline=True)

        # Add last winners if available
        if chat_rewards_data.get('last_winners'):
            winners_text = '\n'.join([
                f'<@{user_id}>'
                for user_id in chat_rewards_data['last_winners'][:5]
            ])
            embed.add_field(name='🏆 Last Winners',
                            value=winners_text,
                            inline=False)

        embed.set_footer(text='Chat in eligible channels to participate!')

        # Send or update panel
        if chat_reward_panel_message:
            try:
                await chat_reward_panel_message.edit(embed=embed)
            except:
                # Message was deleted, send new one
                chat_reward_panel_message = await panel_channel.send(
                    embed=embed)
                # Save the new message ID
                chat_rewards_data[
                    'panel_message_id'] = chat_reward_panel_message.id
                chat_rewards_data['panel_channel_id'] = panel_channel.id
                save_chat_rewards(chat_rewards_data)
        else:
            chat_reward_panel_message = await panel_channel.send(embed=embed)
            # Save the message ID
            chat_rewards_data[
                'panel_message_id'] = chat_reward_panel_message.id
            chat_rewards_data['panel_channel_id'] = panel_channel.id
            save_chat_rewards(chat_rewards_data)

    except Exception as e:
        print(f'❌ Error creating chat rewards panel: {e}')
        import traceback
        traceback.print_exc()


async def roll_chat_rewards():
    """Select winners and distribute rewards"""
    global chat_participants, next_chat_reward_time

    try:
        guild = bot.get_guild(ALLOWED_SERVER_ID)
        if not guild:
            return

        panel_channel = guild.get_channel(CHAT_REWARD_PANEL_CHANNEL)
        if not panel_channel:
            return

        # Get participants list
        participants_list = list(chat_participants)

        if len(participants_list) == 0:
            # Reset for next round without sending extra message - panel will update automatically
            chat_participants.clear()
            next_chat_reward_time = datetime.now(
                timezone.utc) + timedelta(seconds=CHAT_REWARD_INTERVAL)
            chat_rewards_data[
                'next_roll_time'] = next_chat_reward_time.isoformat()
            chat_rewards_data['last_winners'] = []
            save_chat_rewards(chat_rewards_data)
            return

        # Select winners (up to CHAT_REWARD_WINNERS or all participants if less)
        num_winners = min(CHAT_REWARD_WINNERS, len(participants_list))
        winners = random.sample(participants_list, num_winners)

        # Award gems to winners
        winners_mentions = []
        for user_id in winners:
            member = guild.get_member(user_id)
            if member:
                await update_balance(user_id, CHAT_REWARD_AMOUNT, guild,
                                     member)
                winners_mentions.append(member.mention)

        # Create winners embed
        embed = discord.Embed(
            title='🎉 Chat Rewards - Winners!',
            description=
            f'Congratulations to our {num_winners} lucky winner{"s" if num_winners > 1 else ""}!',
            color=0x57F287,
            timestamp=datetime.utcnow())

        embed.add_field(name='🏆 Winners',
                        value='\n'.join(winners_mentions),
                        inline=False)

        embed.add_field(name='💎 Prize',
                        value=f'{format_gems(CHAT_REWARD_AMOUNT)} gems each',
                        inline=True)

        embed.add_field(name='📊 Total Participants',
                        value=f'{len(participants_list)} users',
                        inline=True)

        embed.set_footer(text='Next draw in 4 hours!')

        # Send winners announcement in the winners channel as a normal message
        winners_channel = guild.get_channel(CHAT_REWARD_WINNERS_CHANNEL)
        if winners_channel:
            winners_text = ' '.join(winners_mentions)
            await winners_channel.send(
                f'🎉 **Chat Rewards Winners!** 🎉\n\nCongratulations {winners_text}! You each won **{format_gems(CHAT_REWARD_AMOUNT)} gems**! 💎'
            )

        # Save winners and reset
        chat_rewards_data['last_winners'] = winners
        chat_rewards_data['next_roll_time'] = (
            datetime.now(timezone.utc) +
            timedelta(seconds=CHAT_REWARD_INTERVAL)).isoformat()
        save_chat_rewards(chat_rewards_data)

        chat_participants.clear()
        next_chat_reward_time = datetime.now(
            timezone.utc) + timedelta(seconds=CHAT_REWARD_INTERVAL)

        print(
            f'✅ Chat rewards rolled: {num_winners} winners selected from {len(participants_list)} participants'
        )

    except Exception as e:
        print(f'❌ Error rolling chat rewards: {e}')
        import traceback
        traceback.print_exc()


async def chat_rewards_task():
    """Task that runs every 4 hours to roll chat rewards"""
    global next_chat_reward_time, chat_reward_panel_message

    await bot.wait_until_ready()

    # Delete old panel message if it exists
    try:
        guild = bot.get_guild(ALLOWED_SERVER_ID)
        if guild:
            old_panel_message_id = chat_rewards_data.get('panel_message_id')
            old_panel_channel_id = chat_rewards_data.get('panel_channel_id')

            if old_panel_message_id and old_panel_channel_id:
                old_channel = guild.get_channel(old_panel_channel_id)
                if old_channel:
                    try:
                        old_message = await old_channel.fetch_message(
                            old_panel_message_id)
                        await old_message.delete()
                        print(f'✅ Deleted old chat rewards panel message')
                    except:
                        print(
                            f'⚠️ Could not delete old panel message (may already be deleted)'
                        )
    except Exception as e:
        print(f'⚠️ Error deleting old panel: {e}')

    # Reset panel message reference
    chat_reward_panel_message = None
    chat_rewards_data['panel_message_id'] = None
    chat_rewards_data['panel_channel_id'] = None
    save_chat_rewards(chat_rewards_data)

    # Initialize next roll time
    if chat_rewards_data.get('next_roll_time'):
        try:
            next_chat_reward_time = datetime.fromisoformat(
                chat_rewards_data['next_roll_time'])
            # Make sure it's timezone-aware
            if next_chat_reward_time.tzinfo is None:
                next_chat_reward_time = next_chat_reward_time.replace(
                    tzinfo=timezone.utc)
            # If the time has passed, roll immediately
            if next_chat_reward_time < datetime.now(timezone.utc):
                next_chat_reward_time = datetime.now(timezone.utc)
        except:
            next_chat_reward_time = datetime.now(
                timezone.utc) + timedelta(seconds=CHAT_REWARD_INTERVAL)
    else:
        next_chat_reward_time = datetime.now(
            timezone.utc) + timedelta(seconds=CHAT_REWARD_INTERVAL)
        chat_rewards_data['next_roll_time'] = next_chat_reward_time.isoformat()
        save_chat_rewards(chat_rewards_data)

    # Create initial panel
    await create_chat_rewards_panel()

    while not bot.is_closed():
        try:
            # Check if chat rewards are enabled
            if chat_rewards_enabled:
                now = datetime.now(timezone.utc)

                if now >= next_chat_reward_time:
                    # Roll rewards
                    await roll_chat_rewards()
                    # Panel will be updated after rolling
                    await create_chat_rewards_panel()
                else:
                    # Only update panel if there are new participants or every 5 minutes
                    await asyncio.sleep(300)  # 5 minutes
                    await create_chat_rewards_panel()
            else:
                # If disabled, just sleep and check again later
                await asyncio.sleep(60)

        except Exception as e:
            print(f'❌ Error in chat rewards task: {e}')
            await asyncio.sleep(60)


async def daily_interest_task():
    """Task that pays daily interest at a fixed time each day"""
    await bot.wait_until_ready()

    print('💰 Starting daily interest task...')

    # Calculate next payout time (24 hours after bot started)
    if interest_data.get('next_payout_time'):
        try:
            next_payout = datetime.fromisoformat(interest_data['next_payout_time'])
            if next_payout.tzinfo is None:
                next_payout = next_payout.replace(tzinfo=timezone.utc)
        except:
            next_payout = datetime.now(timezone.utc) + timedelta(hours=24)
    else:
        next_payout = datetime.now(timezone.utc) + timedelta(hours=24)
        interest_data['next_payout_time'] = next_payout.isoformat()
        save_interest_data(interest_data)

    print(f'📅 Next interest payout scheduled for: {next_payout}')

    while not bot.is_closed():
        try:
            now = datetime.now(timezone.utc)

            # Check if it's time for payout
            if now >= next_payout:
                print('💸 Processing daily interest...')

                guild = bot.get_guild(ALLOWED_SERVER_ID)
                total_paid = 0
                users_paid = 0

                for user_id, user_data in bank_data.items():
                    balance = user_data.get('balance', 0)

                    # Only apply interest if user has positive balance
                    if balance > 0:
                        interest_rate = calculate_interest(user_id)
                        interest = int(balance * (interest_rate / 100))

                        if interest > 0:
                            user_data['balance'] += interest
                            user_data['last_interest'] = now.isoformat()
                            total_paid += interest
                            users_paid += 1

                # Save all changes
                save_data(bank_data)

                # Update interest tracking
                interest_data['last_payout_time'] = now.isoformat()
                next_payout = now + timedelta(hours=24)
                interest_data['next_payout_time'] = next_payout.isoformat()
                save_interest_data(interest_data)

                print(f'✅ Daily interest paid: {format_gems(total_paid)} gems to {users_paid} users')
                print(f'📅 Next payout: {next_payout}')

            # Check every 5 minutes
            await asyncio.sleep(300)

        except Exception as e:
            print(f'❌ Error in daily interest task: {e}')
            import traceback
            traceback.print_exc()
            await asyncio.sleep(300)


if __name__ == '__main__':
    TOKEN = os.getenv('DISCORD_TOKEN', 'MTQzNDE4ODgyMDA0NzMzMTQyOQ.G4cILG.PSJ1Pl83k2gfzTB5DawAOUBeb6EsgaztAgp28U')
    print('🚀 Starting bot...')
    bot.run(TOKEN)