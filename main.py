import discord, os, random
from discord.ext import commands
from discord import app_commands

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

saldos = {}
apostas_ativas = {}
historico = {}
wins = {}
losses = {}
config = {"cargo_auto": None, "canal_logs": None}

def is_adm(interaction):
    nome = interaction.user.name.lower()
    return interaction.user.id == interaction.guild.owner_id or interaction.user.guild_permissions.administrator or "jiujiteiro" in nome or "jujiteiro" in nome

def get_saldo(uid):
    if uid not in saldos:
        saldos[uid] = 100
    return saldos[uid]

@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"Online: {bot.user}")

@bot.event
async def on_member_join(member):
    if config["cargo_auto"]:
        role = member.guild.get_role(config["cargo_auto"])
        if role:
            try: await member.add_roles(role)
            except: pass

# ===== ORG =====
@bot.tree.command(name="painelorg", description="Painel da ORG com regras")
async def painelorg(interaction: discord.Interaction):
    embed = discord.Embed(title="🐔 GALINHA APOSTAS - ORG", description="**BEM-VINDO A ORG!**\n\n**Como apostar:**\n1. Veja /verapostas\n2. Aposte com /apostar\n3. ADM encerra com /resultado\n\n**Filas:** /criarfila\n**Ticket:** /ticket\n**Ranking:** /ranking\n\n**Regras:** Sem xingar, sem vazar aposta, pague o que deve!", color=0xffd700)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="saldo", description="Ver teu saldo")
async def saldo(interaction: discord.Interaction):
    await interaction.response.send_message(f"🐔 {interaction.user.mention} teu saldo: **{get_saldo(interaction.user.id)} moedas**", ephemeral=True)

@bot.tree.command(name="addsaldo", description="ADM adiciona saldo")
async def addsaldo(interaction: discord.Interaction, membro: discord.Member, valor: int):
    if not is_adm(interaction):
        return await interaction.response.send_message("Só ADM / Dono / jiujiteiro!", ephemeral=True)
    saldos[membro.id] = get_saldo(membro.id) + valor
    await interaction.response.send_message(f"✅ {valor} moedas pra {membro.mention}! Saldo: {saldos[membro.id]}")

@bot.tree.command(name="criaraposta", description="Criar aposta ex: Time A vs Time B")
async def criaraposta(interaction: discord.Interaction, id_aposta: str, descricao: str, opcao1: str, opcao2: str):
    if not is_adm(interaction):
        return await interaction.response.send_message("Só ADM!", ephemeral=True)
    apostas_ativas[id_aposta] = {"descricao": descricao, "op1": opcao1, "op2": opcao2, "apostas": []}
    embed = discord.Embed(title=f"🔥 NOVA APOSTA - {id_aposta}", description=f"**{descricao}**\n\n1️⃣ {opcao1}\n2️⃣ {opcao2}\n\nAposte com /apostar", color=0xff0000)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="verapostas", description="Ver apostas abertas")
async def verapostas(interaction: discord.Interaction):
    if not apostas_ativas:
        return await interaction.response.send_message("Nenhuma aposta aberta!", ephemeral=True)
    t = ""
    for k,v in apostas_ativas.items():
        t += f"**{k}** - {v['descricao']}\n1️⃣ {v['op1']} | 2️⃣ {v['op2']}\n\n"
    await interaction.response.send_message(t)

@bot.tree.command(name="apostar", description="Apostar em um time")
async def apostar(interaction: discord.Interaction, id_aposta: str, opcao: str, valor: int):
    if id_aposta not in apostas_ativas:
        return await interaction.response.send_message("Aposta não encontrada!", ephemeral=True)
    if get_saldo(interaction.user.id) < valor:
        return await interaction.response.send_message(f"Saldo insuficiente! Tens {get_saldo(interaction.user.id)}", ephemeral=True)
    saldos[interaction.user.id] -= valor
    apostas_ativas[id_aposta]["apostas"].append({"user": interaction.user.id, "opcao": opcao, "valor": valor})
    await interaction.response.send_message(f"✅ Apostou {valor} em {opcao} na {id_aposta}! Saldo: {saldos[interaction.user.id]}")

@bot.tree.command(name="resultado", description="Encerrar aposta e dar prêmio")
async def resultado(interaction: discord.Interaction, id_aposta: str, vencedor: str):
    if not is_adm(interaction):
        return await interaction.response.send_message("Só ADM!", ephemeral=True)
    if id_aposta not in apostas_ativas:
        return await interaction.response.send_message("Aposta não encontrada!", ephemeral=True)
    dados = apostas_ativas.pop(id_aposta)
    ganh = [a for a in dados["apostas"] if a["opcao"] == vencedor]
    perd = [a for a in dados["apostas"] if a["opcao"] != vencedor]
    for g in ganh:
        premio = g["valor"]*2
        saldos[g["user"]] = get_saldo(g["user"]) + premio
        historico[g["user"]] = historico.get(g["user"], 0) + premio
        wins[g["user"]] = wins.get(g["user"], 0) + 1
    for p in perd:
        losses[p["user"]] = losses.get(p["user"], 0) + 1
    texto = f"🏁 **RESULTADO {id_aposta}** - Vencedor: {vencedor}\n\n"
    for g in ganh:
        texto += f"<@{g['user']}> ganhou {g['valor']*2} moedas!\n"
    if not ganh:
        texto += "Ninguém ganhou."
    await interaction.response.send_message(texto)

@bot.tree.command(name="ranking", description="Quem mais ganhou na org")
async def ranking(interaction: discord.Interaction):
    if not historico:
        return await interaction.response.send_message("Ninguém ganhou ainda!")
    ord = sorted(historico.items(), key=lambda x: x[1], reverse=True)[:10]
    t = "🏆 **RANKING GALINHA APOSTAS**\n\n"
    for i,(u,tot) in enumerate(ord,1):
        t += f"{i}º - <@{u}> - {tot} moedas\n"
    await interaction.response.send_message(t)

@bot.tree.command(name="apostas", description="Ver wins e derrotas de alguém")
async def apostas_cmd(interaction: discord.Interaction, membro: discord.Member):
    w = wins.get(membro.id, 0)
    l = losses.get(membro.id, 0)
    await interaction.response.send_message(f"📊 {membro.mention} - **{w} wins** | **{l} derrotas** | Saldo: {get_saldo(membro.id)}")

# ===== FILA =====
@bot.tree.command(name="criarfila", description="Criar filas do apostado")
async def criarfila(interaction: discord.Interaction):
    embed = discord.Embed(title="🎮 FILAS DO APOSTADO - GALINHA APOSTAS", description="**1x1 MOBILE**\n💰 0,25 centavos - Gel Normal\n💰 0,25 centavos - Gel Infinito\n\n**Como entrar:**\nReaja ou abra um ticket e fale: Quero fila 1x1\n\n**Regras:** Sem emulador, sem hack, print do resultado!", color=0x00ff00)
    await interaction.response.send_message(embed=embed)

# ===== IA =====
@bot.tree.command(name="assistentevirtual", description="IA muito inteligente da ORG")
async def ia(interaction: discord.Interaction, pergunta: str):
    await interaction.response.defer()
    p = pergunta.lower()
    if "apost" in p: r = "Use /verapostas pra ver apostas e /apostar pra apostar! Boa sorte na GALINHA APOSTAS!"
    elif "saldo" in p: r = "Use /saldo pra ver teu saldo. Pede pro ADM usar /addsaldo se precisar."
    elif "fila" in p: r = "Temos fila 1x1 Mobile 0,25c Gel Normal e Infinito! Use /criarfila pra ver."
    elif "pix" in p: r = "Use /pix pra ver o PIX da org pra pagar tua aposta!"
    elif "regras" in p: r = "Sem xingar, sem vazar aposta, pague o que deve. Veja tudo no /painelorg."
    else: r = f"Entendi: '{pergunta}'. Na GALINHA APOSTAS tu aposta com /apostar, vê fila com /criarfila, saldo com /saldo e ranking com /ranking. Quer que eu explique alguma?"
    await interaction.followup.send(f"🤖 {r}")

# ===== CARGO AUTO =====
@bot.tree.command(name="addcargoautomatico", description="Adicionar cargo automático pra todos os membros")
async def addcargo(interaction: discord.Interaction, cargo: discord.Role):
    if not is_adm(interaction):
        return await interaction.response.send_message("Só ADM!", ephemeral=True)
    config["cargo_auto"] = cargo.id
    for m in interaction.guild.members:
        try: await m.add_roles(cargo)
        except: pass
    await interaction.response.send_message(f"✅ Cargo {cargo.mention} adicionado em todos os membros e nos novos que entrarem!")

# ===== ROLETA =====
@bot.tree.command(name="roleta", description="Roleta da sorte")
async def roleta(interaction: discord.Interaction):
    premios = ["10 moedas", "50 moedas", "100 moedas", "Nada 😢", "200 moedas JACKPOT!", "5 moedas", "Nada 😢", "30 moedas"]
    premio = random.choice(premios)
    if "moedas" in premio:
        valor = int(premio.split()[0])
        saldos[interaction.user.id] = get_saldo(interaction.user.id) + valor
        await interaction.response.send_message(f"🎡 {interaction.user.mention} girou e ganhou **{premio}**! Saldo: {saldos[interaction.user.id]}")
    else:
        await interaction.response.send_message(f"🎡 {interaction.user.mention} girou e ganhou **Nada**! Tenta de novo!")

# ===== AUTOMENSAGEM / DIVULGAÇÃO / PIX =====
@bot.tree.command(name="automensagem", description="Mandar automensagem descrita por ti")
async def automsg(interaction: discord.Interaction, canal: discord.TextChannel, texto: str):
    if not is_adm(interaction):
        return await interaction.response.send_message("Só ADM!", ephemeral=True)
    await canal.send(texto)
    await interaction.response.send_message("Mensagem enviada ✅", ephemeral=True)

@bot.tree.command(name="divulgacao", description="Texto pronto pra divulgar a ORG")
async def divulgacao(interaction: discord.Interaction):
    texto = "🐔 **GALINHA APOSTAS - A MELHOR ORG DE APOSTADO!**\n\n🔥 Apostas 1x1 Mobile 0,25c\n🎡 Roleta da sorte\n🏆 Ranking com prêmios\n🎫 Suporte com ticket\n\nEntra no nosso Discord e vem apostar! Cola com a gente!"
    await interaction.response.send_message(texto, ephemeral=True)

@bot.tree.command(name="pix", description="Ver PIX da ORG")
async def pix(interaction: discord.Interaction):
    await interaction.response.send_message("💰 **PIX GALINHA APOSTAS:**\n`SEU_PIX_AQUI`\n\nManda o comprovante no ticket depois de pagar!", ephemeral=True)

# ===== MODERAÇÃO =====
@bot.tree.command(name="ban", description="Banir pessoa mencionada")
async def ban(interaction: discord.Interaction, membro: discord.Member, motivo: str = "Sem motivo"):
    if not is_adm(interaction):
        return await interaction.response.send_message("Só ADM!", ephemeral=True)
    await membro.ban(reason=motivo)
    await interaction.response.send_message(f"✅ {membro.mention} banido! Motivo: {motivo}")

@bot.tree.command(name="expulsar", description="Expulsar pessoa da ORG")
async def expulsar(interaction: discord.Interaction, membro: discord.Member, motivo: str = "Sem motivo"):
    if not is_adm(interaction):
        return await interaction.response.send_message("Só ADM!", ephemeral=True)
    await membro.kick(reason=motivo)
    await interaction.response.send_message(f"✅ {membro.mention} expulso da ORG! Motivo: {motivo}")

@bot.tree.command(name="castigar", description="Castigar pessoa mencionada")
async def castigar(interaction: discord.Interaction, membro: discord.Member, minutos: int = 10):
    if not is_adm(interaction):
        return await interaction.response.send_message("Só ADM!", ephemeral=True)
    await membro.timeout(discord.utils.utcnow() + discord.timedelta(minutes=minutos))
    await interaction.response.send_message(f"🔇 {membro.mention} castigado por {minutos} min!")

# ===== CONFIG / TICKET =====
@bot.tree.command(name="botconfig", description="Configuração do Bot de todas as funções e cargos")
async def botconfig(interaction: discord.Interaction):
    if not is_adm(interaction):
        return await interaction.response.send_message("Só ADM!", ephemeral=True)
    cargo = f"<@&{config['cargo_auto']}>" if config["cargo_auto"] else "Nenhum"
    embed = discord.Embed(title="⚙️ BOTCONFIG - GALINHA APOSTAS", description=f"**Cargo Automático:** {cargo}\n**Apostas Ativas:** {len(apostas_ativas)}\n**Total Membros com Saldo:** {len(saldos)}\n\n**ADMs:** Dono do servidor + jiujiteiro\n**Comandos:** /painelorg /criaraposta /apostar /resultado /ranking /apostas /criarfila /roleta /ticket /pix", color=0x00ffff)
    await interaction.response.send_message(embed=embed, ephemeral=True)

class TicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
    @discord.ui.button(label="🎫 Abrir Ticket", style=discord.ButtonStyle.green, custom_id="abrir_ticket")
    async def abrir(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        overwrites = {guild.default_role: discord.PermissionOverwrite(view_channel=False), interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True), guild.me: discord.PermissionOverwrite(view_channel=True)}
        ch = await guild.create_text_channel(f"ticket-{interaction.user.name}", overwrites=overwrites)
        await ch.send(f"{interaction.user.mention} Ticket aberto! Fala o que tu precisa.")
        await interaction.response.send_message(f"Ticket: {ch.mention}", ephemeral=True)

@bot.tree.command(name="ticket", description="Criar painel de ticket")
async def ticket(interaction: discord.Interaction):
    embed = discord.Embed(title="🎫 SUPORTE GALINHA APOSTAS", description="Clique no botão pra abrir um ticket!", color=0x00ff00)
    await interaction.response.send_message(embed=embed, view=TicketView())

bot.run(os.getenv("DISCORD_TOKEN"))
