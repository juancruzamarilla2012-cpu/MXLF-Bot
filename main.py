import discord
from discord.ext import commands, tasks
from discord import app_commands
from datetime import datetime, timedelta
import sqlite3
import config
import database

intents = discord.Intents.default()
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

db = sqlite3.connect("mxlf.db")
cursor = db.cursor()

def tiene_rol(member, nombre):
    return discord.utils.get(member.roles, name=nombre)

@bot.event
async def on_ready():
    await bot.tree.sync()
    revisar_arrestos.start()
    print("MXLF Bot encendido")

@bot.tree.command(name="arrestar")
async def arrestar(interaction: discord.Interaction, usuario: discord.Member, dias: int, motivo: str):
    if not tiene_rol(interaction.user, config.ROL_ARRESTAR):
        return await interaction.response.send_message("❌ No tienes permiso.", ephemeral=True)

    if dias > config.MAX_DIAS_ARRESTO:
        return await interaction.response.send_message("❌ Máximo 28 días.", ephemeral=True)

    rol = discord.utils.get(interaction.guild.roles, name=config.ROL_ARRESTADO)
    await usuario.add_roles(rol)

    fin = datetime.utcnow() + timedelta(days=dias)
    cursor.execute("INSERT INTO arrestos VALUES (?,?)", (usuario.id, fin.isoformat()))
    db.commit()

    await interaction.response.send_message(
        f"🚓 {usuario.mention} arrestado por {dias} días.\nMotivo: {motivo}"
    )

@bot.tree.command(name="liberar")
async def liberar(interaction: discord.Interaction, usuario: discord.Member):
    if not tiene_rol(interaction.user, config.ROL_ARRESTAR):
        return await interaction.response.send_message("❌ No tienes permiso.", ephemeral=True)

    rol = discord.utils.get(interaction.guild.roles, name=config.ROL_ARRESTADO)
    await usuario.remove_roles(rol)

    cursor.execute("DELETE FROM arrestos WHERE user_id=?", (usuario.id,))
    db.commit()

    await interaction.response.send_message(f"🔓 {usuario.mention} liberado.")

@bot.tree.command(name="warn")
async def warn(interaction: discord.Interaction, usuario: discord.Member, motivo: str):
    if not tiene_rol(interaction.user, config.ROL_ADMIN):
        return await interaction.response.send_message("❌ Solo administradores.", ephemeral=True)

    cursor.execute("INSERT INTO warns VALUES (?,?)", (usuario.id, motivo))
    db.commit()

    await interaction.response.send_message(f"⚠️ Warn aplicado a {usuario.mention}.")

@bot.tree.command(name="warns")
async def ver_warns(interaction: discord.Interaction, usuario: discord.Member):
    cursor.execute("SELECT motivo FROM warns WHERE user_id=?", (usuario.id,))
    warns = cursor.fetchall()

    if not warns:
        return await interaction.response.send_message("✅ Sin warns.")

    texto = "\n".join([f"- {w[0]}" for w in warns])
    await interaction.response.send_message(
        f"⚠️ Warns de {usuario.mention}:\n{texto}"
    )

@tasks.loop(minutes=1)
async def revisar_arrestos():
    ahora = datetime.utcnow()
    cursor.execute("SELECT user_id, fin FROM arrestos")
    for user_id, fin in cursor.fetchall():
        if ahora >= datetime.fromisoformat(fin):
            for guild in bot.guilds:
                member = guild.get_member(user_id)
                if member:
                    rol = discord.utils.get(guild.roles, name=config.ROL_ARRESTADO)
                    await member.remove_roles(rol)
            cursor.execute("DELETE FROM arrestos WHERE user_id=?", (user_id,))
            db.commit()

bot.run(config.TOKEN)
