import discord
from discord.ext import commands
import os
import zipfile
import aiofiles
import shutil
import openai  # OpenAI for AI functionality

# Bot setup
intents = discord.Intents.default()
intents.messages = True
intents.message_content = True
bot = commands.Bot(command_prefix='/', intents=intents)

# OpenAI API key (set your OpenAI API key here)
openai.api_key = "YOUR_OPENAI_API_KEY"

# In-memory storage for projects and active work sessions
projects = {}
active_sessions = {}  # Maps user IDs to active projects

# Command to create a new project
@bot.command()
async def new(ctx, project_name):
    if project_name in projects:
        await ctx.send(f"Project `{project_name}` already exists!")
    else:
        projects[project_name] = {"files": {}, "history": []}
        await ctx.send(f"Project `{project_name}` has been created!")

# Command to list all projects
@bot.command()
async def projects(ctx):
    if projects:
        project_names = "\n".join(projects.keys())
        await ctx.send(f"Projects:\n{project_names}")
    else:
        await ctx.send("No projects found!")

# Command to work on a project (enter work mode)
@bot.command()
async def work(ctx, project_name):
    if project_name not in projects:
        await ctx.send(f"Project `{project_name}` does not exist!")
    else:
        active_sessions[ctx.author.id] = project_name
        await ctx.send(f"You are now working on project `{project_name}`. Mention me (@BotName) to ask questions or get help!")

# Command to stop work mode
@bot.command()
async def stop_work(ctx):
    if ctx.author.id not in active_sessions:
        await ctx.send("You are not currently working on any project!")
    else:
        project_name = active_sessions[ctx.author.id]
        await ctx.send(f"Are you sure you want to stop working on `{project_name}`? Type `yes` to confirm.")
        
def check(m):
            return m.author == ctx.author and m.content.lower() == "yes"

        try:
            await bot.wait_for("message", check=check, timeout=30)
            del active_sessions[ctx.author.id]
            await ctx.send(f"Work session on `{project_name}` has ended. All changes have been saved.")
        except discord.TimeoutError:
            await ctx.send("Confirmation timed out. Work session not ended.")

# Command to add or update a file in a project
@bot.command()
async def work_file(ctx, project_name, file_name, *, content):
    if project_name not in projects:
        await ctx.send(f"Project `{project_name}` does not exist!")
    else:
        projects[project_name]["files"][file_name] = content
        projects[project_name]["history"].append(f"Updated file `{file_name}`.")
        await ctx.send(f"File `{file_name}` has been added/updated in project `{project_name}`.")

# Command to download a project as a ZIP file
@bot.command()
async def download(ctx, project_name):
    if project_name not in projects:
        await ctx.send(f"Project `{project_name}` does not exist!")
    else:
        # Create a temporary directory for the project
        os.makedirs(f"temp/{project_name}", exist_ok=True)

        # Save files to the directory
        for file_name, content in projects[project_name]["files"].items():
            async with aiofiles.open(f"temp/{project_name}/{file_name}", mode='w') as f:
                await f.write(content)

        # Create a ZIP file
        zip_path = f"temp/{project_name}.zip"
        with zipfile.ZipFile(zip_path, 'w') as zipf:
            for root, _, files in os.walk(f"temp/{project_name}"):
                for file in files:
                    zipf.write(os.path.join(root, file),
                               os.path.relpath(os.path.join(root, file), f"temp/{project_name}"))

        # Send the ZIP file
        await ctx.send(file=discord.File(zip_path))

        # Clean up
        shutil.rmtree(f"temp/{project_name}")
        os.remove(zip_path)

# Respond to pings in work mode
@bot.event
async def on_message(message):
    if message.author.bot:
        return

    if message.mentions:
        bot_id = bot.user.id
        if any(user.id == bot_id for user in message.mentions):
            user_id = message.author.id
            if user_id in active_sessions:
                project_name = active_sessions[user_id]
                
                # Generate AI response using OpenAI
                response = openai.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": f"You are assisting with the project `{project_name}`."},
                        {"role": "user", "content": message.content}
                    ]
                )
                await message.channel.send(response.choices[0].message["content"])
            else:
                await message.channel.send("You are not currently working on any project. Use `/work <project_name>` to start.")

    await bot.process_commands(message)

# Run the bot
bot.run("YOUR_BOT_TOKEN")
