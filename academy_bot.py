#!/usr/bin/env python3
"""Discord bot for the Hollywood AI Music and Acting Academy.

Setup:
    pip install -r requirements.txt
    export DISCORD_TOKEN="your bot token"
    python academy_bot.py

Optional environment variables:
    GUILD_ID                 Server ID for instant slash-command updates
    WELCOME_CHANNEL_ID       Channel for welcome messages
    APPLICATIONS_CHANNEL_ID  Staff channel that receives place requests
"""

from __future__ import annotations

import os
import re
from typing import Final

import discord
from discord import app_commands
from discord.ext import commands

from academy_docs import ACADEMY, PLEDGE, TRACKS, WEEK

TEAL: Final = discord.Colour(0x0F2E36)
AMBER: Final = discord.Colour(0xF5B93A)
SAMPLE_NOTE: Final = "Course names and schedule are sample content."
QUIZ_TIMEOUT: Final = 300
EMAIL_PATTERN: Final = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def env_int(name: str) -> int | None:
    value = os.getenv(name, "").strip()
    return int(value) if value.isdigit() else None


GUILD_ID = env_int("GUILD_ID")
WELCOME_CHANNEL_ID = env_int("WELCOME_CHANNEL_ID")
APPLICATIONS_CHANNEL_ID = env_int("APPLICATIONS_CHANNEL_ID")

QUIZ = {
    "Music": [
        {
            "q": "Two people write a song together. What should they do before releasing it?",
            "o": ["Agree on and sign a split sheet", "Wait to see if it charts", "Let the label decide later"],
            "a": 0,
            "w": "Splits are easiest to settle before any money arrives.",
        },
        {
            "q": "A mix sounds harsh in the upper mids. What do you try first?",
            "o": ["Turn everything up", "Find the clashing parts and carve space with EQ", "Add reverb to everything"],
            "a": 1,
            "w": "Cutting the clash usually works better than adding more.",
        },
        {
            "q": "A director says your cue is too busy under dialogue. You...",
            "o": ["Make the cue louder", "Argue that it works on its own", "Thin the arrangement so the dialogue stays clear"],
            "a": 2,
            "w": "Music under dialogue serves the scene.",
        },
        {
            "q": "An AI tool drafts a chorus you like. What do you do?",
            "o": ["Keep it and say nothing", "Note the tool in your session notes and check its terms", "Delete the session"],
            "a": 1,
            "w": "Document AI contributions and read the tool's terms before you release.",
        },
        {
            "q": "What is a sync license about?",
            "o": ["Playing a song at a live gig", "Registering a song title", "Using a song with moving picture"],
            "a": 2,
            "w": "Sync means pairing music with picture.",
        },
    ],
    "Acting": [
        {
            "q": "In the wide shot you held the cup in your right hand. For the close-up you...",
            "o": ["Switch to your left hand for variety", "Hold it in your right hand, same as the wide", "Put the cup down"],
            "a": 1,
            "w": "Both shots get cut together, so props and actions have to match.",
        },
        {
            "q": "A producer asks to scan your face for a digital double. What do you do first?",
            "o": ["Ask for a written release that states scope, pay and duration", "Reply yes to keep the job", "Send a few photos to be safe"],
            "a": 0,
            "w": "Get the terms in writing before any scan: use, pay and duration.",
        },
        {
            "q": "You are setting up a self-tape. Where should the main light come from?",
            "o": ["A window behind you", "Straight overhead", "In front of you, a little above eye level"],
            "a": 2,
            "w": "Soft light from the front keeps your face readable on camera.",
        },
        {
            "q": "You get a new scene. What is your first step?",
            "o": ["Decide how every line should sound", "Find what your character wants in the scene", "Skip to the last page"],
            "a": 1,
            "w": "Wanting something drives every beat. The line readings follow from it.",
        },
        {
            "q": "A studio wants to dub your voice into another language with AI. What do you check?",
            "o": ["What the license covers and how long it lasts", "Nothing, dubbing is routine", "Only the fee"],
            "a": 0,
            "w": "Consent should name the use, languages and time period, and you should be able to withdraw it.",
        },
    ],
}


class QuizView(discord.ui.View):
    """A private, timeout-protected quiz for one person."""

    def __init__(self, track: str, user_id: int) -> None:
        super().__init__(timeout=QUIZ_TIMEOUT)
        self.track = track
        self.user_id = user_id
        self.questions = QUIZ[track]
        self.index = 0
        self.score = 0
        self.show_question()

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "This quiz belongs to someone else. Run /quiz to start yours.",
                ephemeral=True,
            )
            return False
        return True

    def embed(self, extra: tuple[str, str] | None = None) -> discord.Embed:
        question = self.questions[self.index]
        embed = discord.Embed(
            title=f"{self.track} quiz: call {self.index + 1} of {len(self.questions)}",
            description=question["q"],
            colour=TEAL,
        )
        if extra:
            embed.add_field(name=extra[0], value=extra[1], inline=False)
        return embed

    def show_question(self) -> None:
        self.clear_items()
        question = self.questions[self.index]
        for index, answer in enumerate(question["o"]):
            button = discord.ui.Button(label=answer[:80], style=discord.ButtonStyle.secondary)
            button.callback = self.make_answer(index)
            self.add_item(button)

    def make_answer(self, choice: int):
        async def callback(interaction: discord.Interaction) -> None:
            question = self.questions[self.index]
            correct = choice == question["a"]
            self.score += int(correct)
            self.clear_items()
            last = self.index + 1 >= len(self.questions)
            next_button = discord.ui.Button(
                label="See result" if last else "Next call",
                style=discord.ButtonStyle.primary,
            )
            next_button.callback = self.next_step
            self.add_item(next_button)
            explanation = question["w"]
            if not correct:
                explanation += f"\nBest answer: {question['o'][question['a']]}"
            await interaction.response.edit_message(
                embed=self.embed(("Right." if correct else "Not quite.", explanation)),
                view=self,
            )

        return callback

    async def next_step(self, interaction: discord.Interaction) -> None:
        self.index += 1
        if self.index >= len(self.questions):
            count = len(self.questions)
            grade = "Wrap party" if self.score == count else "Good takes" if self.score >= 3 else "Another rehearsal"
            self.clear_items()
            self.stop()
            result = discord.Embed(
                title=f"{self.track} quiz: scene wrapped",
                description=f"You got {self.score} of {count} right. {grade}.",
                colour=AMBER,
            )
            await interaction.response.edit_message(embed=result, view=None)
            return

        self.show_question()
        await interaction.response.edit_message(embed=self.embed(), view=self)


class ApplyModal(discord.ui.Modal, title="Request a place"):
    name = discord.ui.TextInput(label="Your name", max_length=80)
    email = discord.ui.TextInput(label="Email", max_length=120)
    track = discord.ui.TextInput(label="Track: music, acting or both", max_length=20)
    experience = discord.ui.TextInput(
        label="Experience",
        style=discord.TextStyle.paragraph,
        required=False,
        max_length=400,
    )

    async def on_submit(self, interaction: discord.Interaction) -> None:
        email = str(self.email).strip()
        if not EMAIL_PATTERN.fullmatch(email):
            await interaction.response.send_message(
                "That email address doesn't look right. Run /apply again and check it.",
                ephemeral=True,
            )
            return

        track = str(self.track).strip().lower()
        if track not in {"music", "acting", "both"}:
            await interaction.response.send_message(
                "Choose music, acting, or both as the track. Run /apply to try again.",
                ephemeral=True,
            )
            return

        channel = (
            interaction.client.get_channel(APPLICATIONS_CHANNEL_ID)
            if APPLICATIONS_CHANNEL_ID
            else None
        )
        if channel is None or not isinstance(channel, (discord.TextChannel, discord.Thread)):
            await interaction.response.send_message(
                "Applications aren't open on this server yet. Ask a staff member to set them up.",
                ephemeral=True,
            )
            return

        embed = discord.Embed(title="New place request", colour=AMBER)
        embed.add_field(name="Name", value=str(self.name).strip() or "Not given")
        embed.add_field(name="Email", value=email)
        embed.add_field(name="Track", value=track.title())
        embed.add_field(
            name="Experience",
            value=str(self.experience).strip() or "Not given",
            inline=False,
        )
        embed.set_footer(text=f"From {interaction.user} (ID {interaction.user.id})")

        try:
            await channel.send(embed=embed)
        except (discord.Forbidden, discord.HTTPException):
            await interaction.response.send_message(
                "I couldn't deliver the request. Ask a staff member to check the applications channel.",
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            "Request sent. We will email you with audition dates.",
            ephemeral=True,
        )


class RoleView(discord.ui.View):
    """Persistent buttons that toggle the Music and Acting roles."""

    def __init__(self) -> None:
        super().__init__(timeout=None)

    async def toggle(self, interaction: discord.Interaction, role_name: str) -> None:
        if interaction.guild is None:
            await interaction.response.send_message(
                "Role selection is only available inside the server.",
                ephemeral=True,
            )
            return

        role = discord.utils.get(interaction.guild.roles, name=role_name)
        if role is None:
            await interaction.response.send_message(
                f"There is no role named {role_name} yet. Ask staff to create it.",
                ephemeral=True,
            )
            return

        member = interaction.user
        if not isinstance(member, discord.Member):
            await interaction.response.send_message(
                "Role selection is only available inside the server.",
                ephemeral=True,
            )
            return

        try:
            if role in member.roles:
                await member.remove_roles(role, reason="Requested through academy role button")
                message = f"Removed the {role_name} role."
            else:
                await member.add_roles(role, reason="Requested through academy role button")
                message = f"You now have the {role_name} role."
        except discord.Forbidden:
            message = "I can't manage that role. Ask staff to move my role above it."
        except discord.HTTPException:
            message = "Discord couldn't update that role. Please try again."

        await interaction.response.send_message(message, ephemeral=True)

    @discord.ui.button(label="Music", style=discord.ButtonStyle.primary, custom_id="academy:role:music")
    async def music(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self.toggle(interaction, "Music")

    @discord.ui.button(label="Acting", style=discord.ButtonStyle.primary, custom_id="academy:role:acting")
    async def acting(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self.toggle(interaction, "Acting")


class AcademyBot(commands.Bot):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.members = bool(WELCOME_CHANNEL_ID)
        super().__init__(
            command_prefix=commands.when_mentioned,
            intents=intents,
            help_command=None,
        )

    async def setup_hook(self) -> None:
        self.add_view(RoleView())
        if GUILD_ID:
            guild = discord.Object(id=GUILD_ID)
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
        else:
            await self.tree.sync()

    async def on_ready(self) -> None:
        print(f"Logged in as {self.user} (ID {self.user.id})")

    async def on_member_join(self, member: discord.Member) -> None:
        channel = self.get_channel(WELCOME_CHANNEL_ID) if WELCOME_CHANNEL_ID else None
        if isinstance(channel, discord.TextChannel):
            try:
                await channel.send(
                    f"Welcome to {ACADEMY}, {member.mention}. Pick your track below, "
                    "then try /courses or /quiz.",
                    view=RoleView(),
                )
            except discord.Forbidden:
                print(f"Could not send welcome message to channel {channel.id}")


bot = AcademyBot()
TRACK_CHOICES = [app_commands.Choice(name=name, value=name) for name in TRACKS]


@bot.tree.command(name="courses", description="See the courses in a track")
@app_commands.describe(track="Music or Acting")
@app_commands.choices(track=TRACK_CHOICES)
async def courses(
    interaction: discord.Interaction,
    track: app_commands.Choice[str],
) -> None:
    data = TRACKS[track.value]
    lines = [f"**{title}**\n{description}" for title, description, _ in data["courses"]]
    embed = discord.Embed(
        title=f"{track.value} track",
        description=data["intro"] + "\n\n" + "\n\n".join(lines),
        colour=TEAL,
    )
    embed.set_footer(text=SAMPLE_NOTE)
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="schedule", description="See the weekly call sheet")
async def schedule(interaction: discord.Interaction) -> None:
    lines = [
        f"**{day}**: {music}"
        if acting is None
        else f"**{day}**: Music, {music}. Acting, {acting}."
        for day, music, acting in WEEK
    ]
    embed = discord.Embed(
        title="A week on the call sheet",
        description="\n".join(lines),
        colour=TEAL,
    )
    embed.set_footer(text=SAMPLE_NOTE)
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="consent", description="How the academy protects your voice and likeness")
async def consent(interaction: discord.Interaction) -> None:
    embed = discord.Embed(
        title="Your voice and likeness stay yours",
        description="\n".join(f"- {pledge}" for pledge in PLEDGE),
        colour=TEAL,
    )
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="quiz", description="Take a five-question quiz")
@app_commands.describe(track="Music or Acting")
@app_commands.choices(track=TRACK_CHOICES)
async def quiz(
    interaction: discord.Interaction,
    track: app_commands.Choice[str],
) -> None:
    view = QuizView(track.value, interaction.user.id)
    await interaction.response.send_message(embed=view.embed(), view=view, ephemeral=True)


@bot.tree.command(name="apply", description="Request a place at the academy")
async def apply(interaction: discord.Interaction) -> None:
    await interaction.response.send_modal(ApplyModal())


@bot.tree.command(name="roles", description="Post the Music and Acting role buttons")
@app_commands.guild_only()
@app_commands.default_permissions(manage_guild=True)
async def roles(interaction: discord.Interaction) -> None:
    await interaction.response.send_message("Pick your track:", view=RoleView())


def main() -> None:
    token = os.getenv("DISCORD_TOKEN", "").strip()
    if not token:
        raise SystemExit("Set the DISCORD_TOKEN environment variable to your bot token.")
    bot.run(token)


if __name__ == "__main__":
    main()
