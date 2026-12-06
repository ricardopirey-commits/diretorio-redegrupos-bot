import os
import time
import uuid
import telebot
from telebot import types
from cidades_br import UFS_BRASIL, carregar_cidades_por_uf, remover_acentos
import firebase_db

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "SEU_TOKEN_AQUI")

ADMIN_ID_PADRAO = 8986777208
MOD_IDS_RAW = os.getenv(
    "MOD_TELEGRAM_IDS",
    os.getenv("ADMIN_TELEGRAM_ID", str(ADMIN_ID_PADRAO)),
)
MOD_IDS = {
    int(x.strip()) for x in MOD_IDS_RAW.split(",") if x.strip().isdigit()
}
MOD_IDS.discard(0)
if not MOD_IDS:
  MOD_IDS.add(ADMIN_ID_PADRAO)

LINK_SUPORTE_HUMANO = os.getenv(
    "LINK_SUPORTE_HUMANO", "https://t.me/ricardorgb"
)
LINK_DIVULGACAO_TG = os.getenv(
    "LINK_DIVULGACAO_TG", "https://t.me/divulgaautomaticorgbBot"
)
LINK_IPTV_P2P = os.getenv(
    "LINK_IPTV_P2P", "https://wa.me/message/UBIRRLBJRNDUP1"
)
LINK_DIVULGACAO_WA = os.getenv(
    "LINK_DIVULGACAO_WA", "https://wa.me/5519990302118?s=t"
)

PIX_COPIA_COLA_VITALICIO = os.getenv(
    "PIX_COPIA_COLA_VITALICIO",
    "00020101021126580014br.gov.bcb.pix013691550829-5735-4b0b-a508-d5fd644c0c8652040000530398654043.505802BR592350 8 1 R P DA F JUSTINO6008CAMPINAS62070503***63043D7A",
)

VALOR_VITALICIO = 3.50

TEXTO_TUTORIAL = (
    "📖 *Como Usar o Diretório RedeGrupos*\n\n"
    "1️⃣ *Buscar Grupos, Canais e Bots:*\n"
    "No menu principal, toque em *Grupos*, *Canais* ou *Bots*, escolha *Cidades*, *Estados*, *Bairros* ou *Nível Brasil*, selecione a localização e a *categoria* para ver os resultados aprovados.\n\n"
    "2️⃣ *Adicionar seu Grupo, Canal ou Bot:*\n"
    "Toque em *Adicionar Grupos*, *Adicionar Canal* ou *Adicionar Bots*, escolha o local (incluindo *Nível Brasil*) e a plataforma, preencha categoria, *@usuario* ou nome completo, foto, descrição, regra e link, e envie para análise da moderação.\n\n"
    "3️⃣ *Acesso Vitalício (R$ 3,50):*\n"
    "Pagamento único para liberar busca e cadastro. Após pagar, toque em *Já paguei — Verificar / Liberar Acesso*, envie o comprovante (foto ou documento) e aguarde a confirmação.\n\n"
    "4️⃣ *Reportar link ou falar com suporte:*\n"
    "Encontrou link quebrado? Use *⚠️ Reportar Link Inválido* no resultado. Precisa de ajuda humana? Toque em *🛟 Suporte (Falar com Humano)*."
)

CATEGORIAS_GRUPOS = [
    "Academia",
    "Amizade",
    "Animais e Natureza",
    "Artesanato",
    "Carros e Motos",
    "Cidades e Regiões",
    "Ciência",
    "Compra e Venda",
    "Concursos",
    "Criptomoedas",
    "Culinária e Receitas",
    "Cursos",
    "Desenhos e Animes",
    "Divulgação",
    "Educação",
    "Emagrecimento",
    "Empreendedorismo",
    "Entretenimento",
    "Esportes",
    "Evangélico",
    "Eventos",
    "Figurinhas e Stickers",
    "Filmes, Séries e TV",
    "Frases e Mensagens",
    "Futebol",
    "Games e Jogos",
    "Ganhar Dinheiro",
    "Imagens",
    "Imobiliária",
    "Investimentos",
    "LGBT",
    "Memes e Humor",
    "Moda e Beleza",
    "Motivação e Autoajuda",
    "Músicas",
    "Namoro e Relacionamento",
    "Notícias",
    "Ofertas e Cupons",
    "Política",
    "Psicologia",
    "Redes Sociais",
    "Religião e Filosofia",
    "Saúde e Bem-estar",
    "Sorteios e Premiações",
    "Tecnologia",
    "Vagas de Emprego",
    "Viagem e Turismo",
    "Outros",
]

bot = telebot.TeleBot(TOKEN)

print("Carregando lista de cidades do Brasil...")
CIDADES_POR_UF = carregar_cidades_por_uf()
print("Cidades carregadas com sucesso!")

PLATAFORMAS = ["Telegram", "WhatsApp", "Facebook", "Discord", "LinkedIn"]

print("Carregando dados do Firebase...")
_DADOS_INICIAIS = firebase_db.carregar_tudo()
BANCO_ITENS = _DADOS_INICIAIS["itens"]
USUARIOS_VITALICIOS = _DADOS_INICIAIS["vitalicios"]
USUARIOS_BANIDOS = _DADOS_INICIAIS["banidos"]
PAGAMENTOS_PENDENTES = _DADOS_INICIAIS["pagamentos"]
SESSAO = {}


def formatar_local(item: dict) -> str:
  uf = item.get("uf", "")
  cidade = item.get("cidade", "")
  bairro = item.get("bairro", "")
  if uf == "BR" or cidade == "Todo o Brasil":
    return "🇧🇷 Nível Brasil (Todo o Brasil)"
  local = f"{cidade} - {uf}".strip(" -")
  if bairro:
    local = f"{bairro} ({local})"
  return local


def enviar_seguro(
    chat_id: int, texto: str, foto_id: str | None = None, reply_markup=None
):
  try:
    if foto_id:
      bot.send_photo(
          chat_id,
          foto_id,
          caption=texto,
          parse_mode="Markdown",
          reply_markup=reply_markup,
      )
    else:
      bot.send_message(
          chat_id,
          texto,
          parse_mode="Markdown",
          reply_markup=reply_markup,
      )
  except Exception:
    try:
      if foto_id:
        bot.send_photo(
            chat_id, foto_id, caption=texto, reply_markup=reply_markup
        )
      else:
        bot.send_message(chat_id, texto, reply_markup=reply_markup)
    except Exception as e:
      print("ERRO_ENVIAR_SEGURO:", chat_id, e)


def is_moderador(uid: int) -> bool:
  return uid in MOD_IDS


def is_banido(uid: int) -> bool:
  return uid in USUARIOS_BANIDOS and not is_moderador(uid)


def tem_acesso_vitalicio(uid: int) -> bool:
  return is_moderador(uid) or uid in USUARIOS_VITALICIOS


def normalizar_username(texto: str) -> str | None:
  limpo = texto.strip()
  if not limpo.startswith("@"):
    limpo = f"@{limpo}"
  usuario_sem_arroba = limpo[1:]
  if len(usuario_sem_arroba) < 3 or any(ch.isspace() for ch in usuario_sem_arroba):
    return None
  return limpo


def notificar_moderadores(texto: str, reply_markup=None):
  for mod_id in MOD_IDS:
    try:
      bot.send_message(mod_id, texto, reply_markup=reply_markup)
    except Exception as e:
      print("ERRO_NOTIFICAR_MOD:", mod_id, e)
      continue


def get_sessao(uid: int) -> dict:
  if uid not in SESSAO:
    SESSAO[uid] = {}
  return SESSAO[uid]


def teclado_menu_principal(uid: int):
  markup = types.InlineKeyboardMarkup(row_width=3)

  markup.add(
      types.InlineKeyboardButton("👥 Grupos", callback_data="nav_grupo"),
      types.InlineKeyboardButton("📢 Canais", callback_data="nav_canal"),
      types.InlineKeyboardButton("🤖 Bots", callback_data="nav_bot"),
  )

  markup.add(
      types.InlineKeyboardButton(
          "➕ Adicionar Grupos", callback_data="add_inicio_grupo"
      )
  )
  markup.add(
      types.InlineKeyboardButton(
          "➕ Adicionar Canal", callback_data="add_inicio_canal"
      )
  )
  markup.add(
      types.InlineKeyboardButton(
          "➕ Adicionar Bots", callback_data="add_inicio_bot"
      )
  )

  markup.add(
      types.InlineKeyboardButton(
          "📢 Contratar Serviços de Divulgação", url=LINK_DIVULGACAO_TG
      )
  )
  markup.add(
      types.InlineKeyboardButton(
          "💬 Contratar Divulgação no WhatsApp", url=LINK_DIVULGACAO_WA
      )
  )
  markup.add(
      types.InlineKeyboardButton(
          "📺 Contratar IPTV ou P2P", url=LINK_IPTV_P2P
      )
  )
  markup.add(
      types.InlineKeyboardButton(
          "🛟 Suporte (Falar com Humano)", url=LINK_SUPORTE_HUMANO
      )
  )
  markup.add(
      types.InlineKeyboardButton(
          "📖 Como Usar o Bot", callback_data="abrir_tutorial"
      )
  )

  if is_moderador(uid):
    pendentes = sum(
        1 for it in BANCO_ITENS.values() if it.get("status") == "pendente"
    )
    markup.add(
        types.InlineKeyboardButton(
            f"🛡️ Fila de Análise ({pendentes})", callback_data="mod_fila"
        )
    )
  elif not tem_acesso_vitalicio(uid):
    markup.add(
        types.InlineKeyboardButton(
            "🔓 Liberar Acesso Vitalício (R$ 3,50)",
            callback_data="pagar_vitalicio",
        )
    )

  return markup


@bot.message_handler(commands=["start", "menu"])
def cmd_start(message):
  uid = message.from_user.id
  if is_banido(uid):
    bot.send_message(message.chat.id, "🚫 Seu acesso a este bot foi bloqueado.")
    return

  SESSAO.pop(uid, None)
  if is_moderador(uid):
    status_acesso = "🛡️ *Modo Moderador (Acesso Total)*"
  elif tem_acesso_vitalicio(uid):
    status_acesso = "✅ *Acesso Vitalício Ativo*"
  else:
    status_acesso = "🔒 *Busca e Cadastro:* Acesso Vitalício por *R$ 3,50*"

  bot.send_message(
      message.chat.id,
      f"🏠 *Menu Principal*\n{status_acesso}\n\nEscolha uma opção abaixo:",
      parse_mode="Markdown",
      reply_markup=teclado_menu_principal(uid),
  )


@bot.message_handler(commands=["tutorial", "ajuda"])
def cmd_tutorial(message):
  uid = message.from_user.id
  if is_banido(uid):
    return
  bot.send_message(
      message.chat.id,
      TEXTO_TUTORIAL,
      parse_mode="Markdown",
      reply_markup=teclado_menu_principal(uid),
  )


@bot.callback_query_handler(func=lambda call: call.data == "abrir_tutorial")
def cb_abrir_tutorial(call):
  bot.answer_callback_query(call.id)
  uid = call.from_user.id
  if is_banido(uid):
    return
  bot.send_message(
      call.message.chat.id,
      TEXTO_TUTORIAL,
      parse_mode="Markdown",
      reply_markup=teclado_menu_principal(uid),
  )


@bot.callback_query_handler(func=lambda call: call.data == "voltar_menu")
def voltar_menu(call):
  bot.answer_callback_query(call.id)
  uid = call.from_user.id
  if is_banido(uid):
    return
  SESSAO.pop(uid, None)
  bot.send_message(
      call.message.chat.id,
      "🏠 *Menu Principal*\n\nEscolha uma opção abaixo:",
      parse_mode="Markdown",
      reply_markup=teclado_menu_principal(uid),
  )


@bot.message_handler(commands=["banir"])
def cmd_banir(message):
  if not is_moderador(message.from_user.id):
    return
  partes = message.text.split()
  if len(partes) < 2 or not partes[1].isdigit():
    bot.reply_to(message, "Uso: `/banir ID_DO_USUARIO`", parse_mode="Markdown")
    return

  alvo_uid = int(partes[1])
  if is_moderador(alvo_uid):
    bot.reply_to(message, "⚠️ Não é possível banir outro moderador.")
    return

  USUARIOS_BANIDOS.add(alvo_uid)
  firebase_db.definir_banido(alvo_uid, True)
  bot.reply_to(
      message,
      f"🔨 Usuário `{alvo_uid}` banido com sucesso.",
      parse_mode="Markdown",
  )


@bot.message_handler(commands=["desbanir"])
def cmd_desbanir(message):
  if not is_moderador(message.from_user.id):
    return
  partes = message.text.split()
  if len(partes) < 2 or not partes[1].isdigit():
    bot.reply_to(message, "Uso: `/desbanir ID_DO_USUARIO`", parse_mode="Markdown")
    return

  alvo_uid = int(partes[1])
  USUARIOS_BANIDOS.discard(alvo_uid)
  firebase_db.definir_banido(alvo_uid, False)
  bot.reply_to(
      message,
      f"✅ Banimento removido do usuário `{alvo_uid}`.",
      parse_mode="Markdown",
  )


@bot.message_handler(commands=["excluir_item"])
def cmd_excluir_item(message):
  if not is_moderador(message.from_user.id):
    return
  partes = message.text.split()
  if len(partes) < 2:
    bot.reply_to(
        message, "Uso: `/excluir_item ID_DO_CADASTRO`", parse_mode="Markdown"
    )
    return

  item_id = partes[1].strip()
  if item_id not in BANCO_ITENS:
    bot.reply_to(message, "⚠️ Cadastro não encontrado.")
    return

  removido = BANCO_ITENS.pop(item_id)
  firebase_db.remover_item(item_id)
  bot.reply_to(
      message,
      f"🗑️ Cadastro `{item_id}` ({removido.get('link') or 'sem link'}) excluído.",
      parse_mode="Markdown",
  )


@bot.message_handler(commands=["liberar", "aprovar"])
def cmd_liberar(message):
  if not is_moderador(message.from_user.id):
    return
  partes = message.text.split()
  if len(partes) < 2 or not partes[1].isdigit():
    bot.reply_to(message, "Uso: `/liberar ID_DO_USUARIO`", parse_mode="Markdown")
    return

  alvo_uid = int(partes[1])
  USUARIOS_VITALICIOS.add(alvo_uid)
  PAGAMENTOS_PENDENTES.pop(alvo_uid, None)
  firebase_db.definir_vitalicio(alvo_uid, True)
  firebase_db.salvar_pagamento_pendente(alvo_uid, None)
  bot.reply_to(
      message,
      f"✅ Acesso vitalício liberado para `{alvo_uid}`.",
      parse_mode="Markdown",
  )
  try:
    bot.send_message(
        alvo_uid,
        "🎉 *Pagamento confirmado!* Seu acesso vitalício foi liberado.",
        parse_mode="Markdown",
        reply_markup=teclado_menu_principal(alvo_uid),
    )
  except Exception:
    pass


@bot.message_handler(commands=["recusar"])
def cmd_recusar(message):
  if not is_moderador(message.from_user.id):
    return
  partes = message.text.split(maxsplit=2)
  if len(partes) < 2 or not partes[1].isdigit():
    bot.reply_to(
        message,
        "Uso: `/recusar ID_DO_USUARIO [motivo opcional]`",
        parse_mode="Markdown",
    )
    return

  alvo_uid = int(partes[1])
  motivo = partes[2].strip() if len(partes) > 2 else ""
  PAGAMENTOS_PENDENTES.pop(alvo_uid, None)
  firebase_db.salvar_pagamento_pendente(alvo_uid, None)

  bot.reply_to(
      message,
      f"❌ Pagamento do usuário `{alvo_uid}` recusado.",
      parse_mode="Markdown",
  )

  aviso = (
      "⚠️ *Pagamento não confirmado / recusado.*\n"
      "Confira o valor de *R$ 3,50* e os dados do Pix, envie o comprovante ou fale com o suporte."
  )
  if motivo:
    aviso += f"\n📌 *Motivo:* {motivo}"

  try:
    bot.send_message(
        alvo_uid,
        aviso,
        parse_mode="Markdown",
        reply_markup=teclado_menu_principal(alvo_uid),
    )
  except Exception:
    pass


def enviar_cobranca_vitalicia(chat_id: int, uid: int):
  tx_id = PAGAMENTOS_PENDENTES.get(uid) or str(uuid.uuid4())[:10].upper()
  PAGAMENTOS_PENDENTES[uid] = tx_id
  firebase_db.salvar_pagamento_pendente(uid, tx_id)

  markup = types.InlineKeyboardMarkup(row_width=1)
  markup.add(
      types.InlineKeyboardButton(
          "✅ Já paguei — Verificar / Liberar Acesso",
          callback_data=f"verificar_pgto_{uid}",
      ),
      types.InlineKeyboardButton("🛟 Suporte Humano", url=LINK_SUPORTE_HUMANO),
      types.InlineKeyboardButton("⬅️ Voltar ao Menu", callback_data="voltar_menu"),
  )

  bot.send_message(
      chat_id,
      f"🔐 *Acesso Vitalício Necessário*\n\n"
      f"Para buscar ou adicionar Grupos, Canais e Bots, o acesso vitalício custa *R$ {VALOR_VITALICIO:.2f}* (pagamento único).\n\n"
      f"📌 *Transação:* `{tx_id}`\n"
      f"💠 *Pix Copia e Cola (R$ 3,50):*\n`{PIX_COPIA_COLA_VITALICIO}`\n\n"
      f"Após pagar, toque em *Já paguei — Verificar / Liberar Acesso* e envie o comprovante (foto ou documento) para análise.",
      parse_mode="Markdown",
      reply_markup=markup,
  )


@bot.callback_query_handler(func=lambda call: call.data == "pagar_vitalicio")
def cb_pagar_vitalicio(call):
  bot.answer_callback_query(call.id)
  uid = call.from_user.id
  if is_banido(uid):
    return
  enviar_cobranca_vitalicia(call.message.chat.id, uid)


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("verificar_pgto_")
)
def cb_verificar_pgto(call):
  uid = call.from_user.id
  if is_banido(uid):
    return
  tx_id = PAGAMENTOS_PENDENTES.get(uid, "N/A")
  bot.answer_callback_query(call.id, "Envie o comprovante para análise.")

  notificar_moderadores(
      f"💳 Verificação de Pagamento (R$ {VALOR_VITALICIO:.2f})\n"
      f"Usuário ID: {uid} (@{call.from_user.username or 'sem_user'})\n"
      f"TxID: {tx_id}\n"
      f"Liberar: /liberar {uid} | Recusar: /recusar {uid} | Banir: /banir {uid}"
  )

  sessao = get_sessao(uid)
  sessao["aguardando"] = "comprovante_pgto"
  bot.send_message(
      call.message.chat.id,
      "📎 Envie agora a *foto ou o arquivo/documento* do seu comprovante Pix aqui no chat para análise:",
      parse_mode="Markdown",
  )


def enviar_resumo_autor(chat_id: int, item: dict):
  local = formatar_local(item)

  legenda = (
      f"📋 *RESUMO DO CADASTRO ENVIADO* (`{item['id']}`)\n"
      f"📌 *Tipo / Plataforma:* {item['tipo'].title()} — {item['plataforma']}\n"
      f"🏷️ *Categoria:* {item.get('categoria') or '-'}\n"
      f"📍 *Local:* {local}\n"
      f"📝 *Descrição:* {item['descricao'] or '-'}\n"
      f"📜 *Regra:* {item['regra'] or '-'}\n"
      f"🔗 *Link:* {item['link'] or '-'}\n"
      f"⏳ *Status:* Aguardando moderação"
  )

  enviar_seguro(chat_id, legenda, foto_id=item.get("foto_id"))


def enviar_card_moderacao(chat_id: int, item: dict):
  local = formatar_local(item)

  nome_autor = item.get("autor_nome") or "-"
  legenda = (
      f"🛡️ *ANÁLISE DE CADASTRO* (`{item['id']}`)\n"
      f"👤 *Autor:* {nome_autor} ({item['autor_user']})\n"
      f"🆔 *ID do Autor:* `{item['autor_id']}`\n"
      f"📌 *Tipo / Plataforma:* {item['tipo'].title()} — {item['plataforma']}\n"
      f"🏷️ *Categoria:* {item.get('categoria') or '-'}\n"
      f"📍 *Local:* {local}\n"
      f"📝 *Descrição:* {item['descricao'] or '-'}\n"
      f"📜 *Regra:* {item['regra'] or '-'}\n"
      f"🔗 *Link:* {item['link'] or '-'}"
  )

  markup = types.InlineKeyboardMarkup(row_width=2)
  markup.add(
      types.InlineKeyboardButton(
          "✅ Aprovar", callback_data=f"mod_aprovar_{item['id']}"
      ),
      types.InlineKeyboardButton(
          "❌ Recusar", callback_data=f"mod_recusar_{item['id']}"
      ),
  )

  enviar_seguro(
      chat_id, legenda, foto_id=item.get("foto_id"), reply_markup=markup
  )


@bot.callback_query_handler(func=lambda call: call.data == "mod_fila")
def cb_mod_fila(call):
  bot.answer_callback_query(call.id)
  if not is_moderador(call.from_user.id):
    return

  pendentes = [
      it for it in BANCO_ITENS.values() if it.get("status") == "pendente"
  ]
  if not pendentes:
    bot.send_message(
        call.message.chat.id,
        "✅ Nenhum cadastro pendente de análise no momento.",
        reply_markup=teclado_menu_principal(call.from_user.id),
    )
    return

  for it in pendentes[:10]:
    enviar_card_moderacao(call.message.chat.id, it)


@bot.callback_query_handler(
    func=lambda call: call.data.startswith(("mod_aprovar_", "mod_recusar_"))
)
def cb_mod_decisao(call):
  if not is_moderador(call.from_user.id):
    bot.answer_callback_query(call.id, "Acesso restrito a moderadores.")
    return

  if call.data.startswith("mod_aprovar_"):
    item_id = call.data.replace("mod_aprovar_", "")
    acao = "aprovado"
  else:
    item_id = call.data.replace("mod_recusar_", "")
    acao = "recusado"

  item = BANCO_ITENS.get(item_id)
  if not item:
    bot.answer_callback_query(call.id, "Cadastro não encontrado.")
    return

  item["status"] = acao
  firebase_db.salvar_item(item_id, item)
  bot.answer_callback_query(
      call.id,
      "Cadastro aprovado!" if acao == "aprovado" else "Cadastro recusado.",
  )

  try:
    bot.edit_message_reply_markup(
        call.message.chat.id, call.message.message_id, reply_markup=None
    )
  except Exception:
    pass

  status_msg = (
      f"🎉 Seu cadastro `{item_id}` foi *APROVADO* e já está disponível na busca!"
      if acao == "aprovado"
      else f"⚠️ Seu cadastro `{item_id}` foi *RECUSADO* pela moderação."
  )
  enviar_seguro(item["autor_id"], status_msg)


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("reportar_link_")
)
def cb_reportar_link(call):
  uid = call.from_user.id
  if is_banido(uid):
    return

  item_id = call.data.replace("reportar_link_", "")
  item = BANCO_ITENS.get(item_id)
  if not item:
    bot.answer_callback_query(call.id, "Item não encontrado.")
    return

  bot.answer_callback_query(
      call.id, "Link reportado para a moderação!", show_alert=True
  )

  local = formatar_local(item)

  notificar_moderadores(
      f"🚨 LINK INVÁLIDO REPORTADO\n"
      f"Cadastro ID: {item['id']}\n"
      f"Tipo/Plat: {item['tipo'].title()} — {item['plataforma']}\n"
      f"Categoria: {item.get('categoria') or '-'}\n"
      f"Local: {local}\n"
      f"Link reportado: {item['link'] or '-'}\n"
      f"Autor: {item.get('autor_nome') or '-'} ({item['autor_user']}) — ID {item['autor_id']}\n\n"
      f"Excluir cadastro: /excluir_item {item['id']}\n"
      f"Banir autor: /banir {item['autor_id']}"
  )


def teclado_escopo(modo: str, tipo: str):
  markup = types.InlineKeyboardMarkup(row_width=1)
  markup.add(
      types.InlineKeyboardButton(
          "🏙️ Cidades", callback_data=f"escopo_{modo}_{tipo}_cidades"
      ),
      types.InlineKeyboardButton(
          "🗺️ Estados", callback_data=f"escopo_{modo}_{tipo}_estados"
      ),
      types.InlineKeyboardButton(
          "🏘️ Bairros", callback_data=f"escopo_{modo}_{tipo}_bairros"
      ),
      types.InlineKeyboardButton(
          "🇧🇷 Nível Brasil", callback_data=f"escopo_{modo}_{tipo}_brasil"
      ),
      types.InlineKeyboardButton("⬅️ Menu Principal", callback_data="voltar_menu"),
  )
  return markup


@bot.callback_query_handler(func=lambda call: call.data.startswith("add_inicio_"))
def add_inicio(call):
  bot.answer_callback_query(call.id)
  uid = call.from_user.id
  if is_banido(uid):
    return
  if not tem_acesso_vitalicio(uid):
    enviar_cobranca_vitalicia(call.message.chat.id, uid)
    return

  tipo = call.data.replace("add_inicio_", "")
  sessao = get_sessao(uid)
  sessao.clear()
  sessao["modo"] = "add"
  sessao["tipo"] = tipo

  nomes = {"grupo": "Grupos", "canal": "Canal", "bot": "Bots"}
  bot.send_message(
      call.message.chat.id,
      f"➕ *Adicionar {nomes.get(tipo, tipo.title())}*\n\nEscolha a opção de busca:",
      parse_mode="Markdown",
      reply_markup=teclado_escopo("add", tipo),
  )


@bot.callback_query_handler(func=lambda call: call.data.startswith("nav_"))
def nav_inicio(call):
  bot.answer_callback_query(call.id)
  uid = call.from_user.id
  if is_banido(uid):
    return
  if not tem_acesso_vitalicio(uid):
    enviar_cobranca_vitalicia(call.message.chat.id, uid)
    return

  tipo = call.data.replace("nav_", "")
  sessao = get_sessao(uid)
  sessao.clear()
  sessao["modo"] = "nav"
  sessao["tipo"] = tipo

  nomes = {"grupo": "Grupos", "canal": "Canais", "bot": "Bots"}
  bot.send_message(
      call.message.chat.id,
      f"🔎 *Buscar {nomes.get(tipo, tipo.title())}*\n\nEscolha como deseja filtrar:",
      parse_mode="Markdown",
      reply_markup=teclado_escopo("nav", tipo),
  )


@bot.callback_query_handler(func=lambda call: call.data.startswith("escopo_"))
def escolher_escopo(call):
  bot.answer_callback_query(call.id)
  if is_banido(call.from_user.id):
    return
  _, modo, tipo, escopo = call.data.split("_")
  uid = call.from_user.id
  sessao = get_sessao(uid)
  sessao["modo"] = modo
  sessao["tipo"] = tipo
  sessao["escopo"] = escopo
  sessao.pop("filtro_categoria", None)

  if escopo == "brasil":
    sessao["uf"] = "BR"
    sessao["cidade"] = "Todo o Brasil"
    sessao["bairro"] = ""
    if modo == "nav":
      abrir_filtro_categoria_busca(call.message.chat.id, uid, sessao)
    else:
      enviar_escolha_tipo_local(
          call.message.chat.id, "🇧🇷 Nível Brasil (Todo o Brasil)"
      )
    return

  markup = types.InlineKeyboardMarkup(row_width=5)
  markup.add(
      *[types.InlineKeyboardButton(uf, callback_data=f"uf_{uf}") for uf in UFS_BRASIL]
  )
  markup.add(types.InlineKeyboardButton("⬅️ Voltar", callback_data="voltar_menu"))

  bot.send_message(
      call.message.chat.id,
      "📍 Selecione a sigla do *Estado (UF)*:",
      parse_mode="Markdown",
      reply_markup=markup,
  )


def enviar_escolha_tipo_local(chat_id: int, local_label: str):
  markup = types.InlineKeyboardMarkup(row_width=3)
  markup.add(
      types.InlineKeyboardButton("👥 Grupo", callback_data="localtipo_grupo"),
      types.InlineKeyboardButton("📢 Canal", callback_data="localtipo_canal"),
      types.InlineKeyboardButton("🤖 Bot", callback_data="localtipo_bot"),
  )
  enviar_seguro(
      chat_id,
      f"📍 *{local_label}*\n\nAdicionar nesta opção:",
      reply_markup=markup,
  )


def abrir_filtro_categoria_busca(chat_id: int, uid: int, sessao: dict):
  tipo = sessao.get("tipo", "grupo")
  if tipo == "grupo":
    sessao.pop("aguardando", None)
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton(
            "🌐 Todas as categorias", callback_data="buscacat_idx_TODAS"
        )
    )
    for idx, cat in enumerate(CATEGORIAS_GRUPOS):
      markup.add(
          types.InlineKeyboardButton(cat, callback_data=f"buscacat_idx_{idx}")
      )
    markup.add(
        types.InlineKeyboardButton("⬅️ Menu Principal", callback_data="voltar_menu")
    )
    bot.send_message(
        chat_id,
        "🏷️ *Filtrar por Categoria*\nEscolha uma categoria para ver os *Grupos*:",
        parse_mode="Markdown",
        reply_markup=markup,
    )
  else:
    sessao["aguardando"] = "busca_categoria_livre"
    rotulo = "Canais" if tipo == "canal" else "Bots"
    bot.send_message(
        chat_id,
        f"🏷️ *Filtrar por Categoria*\nDigite a categoria para buscar *{rotulo}* (ou envie *todas* para ver todos):",
        parse_mode="Markdown",
    )


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("buscacat_idx_")
)
def cb_busca_categoria_grupo(call):
  bot.answer_callback_query(call.id)
  uid = call.from_user.id
  if is_banido(uid):
    return
  sessao = get_sessao(uid)
  valor = call.data.replace("buscacat_idx_", "")
  if valor == "TODAS":
    sessao["filtro_categoria"] = ""
  else:
    sessao["filtro_categoria"] = CATEGORIAS_GRUPOS[int(valor)]
  mostrar_resultados_busca(call.message.chat.id, uid, sessao)


def mostrar_resultados_busca(chat_id: int, uid: int, sessao: dict):
  tipo = sessao.get("tipo")
  uf = sessao.get("uf")
  cidade = sessao.get("cidade")
  bairro = sessao.get("bairro", "")
  filtro_cat = remover_acentos(sessao.get("filtro_categoria", "")).strip().lower()

  encontrados = [
      it
      for it in BANCO_ITENS.values()
      if it.get("status") == "aprovado"
      and it.get("tipo") == tipo
      and (
          cidade == "Todo o Brasil"
          or (
              it.get("uf") == uf
              and (cidade == "Todo o Estado" or it.get("cidade") == cidade)
          )
      )
      and (not bairro or it.get("bairro", "").lower() == bairro.lower())
      and (
          not filtro_cat
          or filtro_cat in remover_acentos(it.get("categoria", "")).lower()
      )
  ]

  if not encontrados:
    local_label = (
        "🇧🇷 Nível Brasil"
        if cidade == "Todo o Brasil"
        else f"*{cidade} - {uf}*"
    )
    cat_info = (
        f" na categoria *{sessao.get('filtro_categoria')}*"
        if sessao.get("filtro_categoria")
        else ""
    )
    enviar_seguro(
        chat_id,
        f"😕 Nenhum *{tipo}* aprovado encontrado em {local_label}{cat_info} ainda.",
        reply_markup=teclado_menu_principal(uid),
    )
    return

  for it in encontrados:
    local = formatar_local(it)

    legenda = (
        f"📌 *{str(it.get('tipo', '')).title()} ({it.get('plataforma', '')})*\n"
        f"🏷️ *Categoria:* {it.get('categoria') or '-'}\n"
        f"📍 *Local:* {local}\n"
        f"📝 *Descrição:* {it.get('descricao') or '-'}\n"
        f"📜 *Regra:* {it.get('regra') or '-'}\n"
        f"🔗 *Link:* {it.get('link') or '-'}"
    )

    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton(
            "⚠️ Reportar Link Inválido",
            callback_data=f"reportar_link_{it['id']}",
        )
    )
    if is_moderador(uid):
      markup.add(
          types.InlineKeyboardButton(
              "🗑️ Excluir Cadastro (Mod)",
              callback_data=f"deletar_item_{it['id']}",
          )
      )

    enviar_seguro(
        chat_id, legenda, foto_id=it.get("foto_id"), reply_markup=markup
    )

  bot.send_message(
      chat_id,
      "Fim dos resultados.",
      reply_markup=teclado_menu_principal(uid),
  )


@bot.callback_query_handler(func=lambda call: call.data.startswith("uf_"))
def escolher_uf(call):
  bot.answer_callback_query(call.id)
  if is_banido(call.from_user.id):
    return
  uf = call.data.replace("uf_", "")
  sessao = get_sessao(call.from_user.id)
  sessao["uf"] = uf
  escopo = sessao.get("escopo", "cidades")

  if escopo == "estados":
    sessao["cidade"] = "Todo o Estado"
    sessao["bairro"] = ""
    if sessao.get("modo") == "nav":
      abrir_filtro_categoria_busca(call.message.chat.id, call.from_user.id, sessao)
    else:
      enviar_escolha_tipo_local(call.message.chat.id, f"Estado {uf}")
    return

  cidades = CIDADES_POR_UF.get(uf, [])
  letras = sorted({remover_acentos(c)[0].upper() for c in cidades if c})

  markup = types.InlineKeyboardMarkup(row_width=6)
  markup.add(*[
      types.InlineKeyboardButton(letra, callback_data=f"letra_{letra}")
      for letra in letras
  ])
  markup.add(types.InlineKeyboardButton("⬅️ Menu Principal", callback_data="voltar_menu"))

  bot.send_message(
      call.message.chat.id,
      f"📍 Estado *{uf}* selecionado.\nEscolha a *letra inicial* da cidade (A a Z):",
      parse_mode="Markdown",
      reply_markup=markup,
  )


@bot.callback_query_handler(func=lambda call: call.data.startswith("letra_"))
def listar_cidades_por_letra(call):
  bot.answer_callback_query(call.id)
  if is_banido(call.from_user.id):
    return
  letra = call.data.replace("letra_", "")
  sessao = get_sessao(call.from_user.id)
  uf = sessao.get("uf", "SP")

  cidades_filtradas = [
      (idx, nome)
      for idx, nome in enumerate(CIDADES_POR_UF.get(uf, []))
      if remover_acentos(nome).upper().startswith(letra)
  ]

  markup = types.InlineKeyboardMarkup(row_width=2)
  for idx, nome in cidades_filtradas:
    markup.add(
        types.InlineKeyboardButton(nome, callback_data=f"cididx_{uf}_{idx}")
    )
  markup.add(
      types.InlineKeyboardButton("⬅️ Escolher outra letra", callback_data=f"uf_{uf}")
  )

  bot.send_message(
      call.message.chat.id,
      f"🏙️ Cidades de *{uf}* com a letra *{letra}* — clique na cidade:",
      parse_mode="Markdown",
      reply_markup=markup,
  )


@bot.callback_query_handler(func=lambda call: call.data.startswith("cididx_"))
def cidade_selecionada(call):
  bot.answer_callback_query(call.id)
  if is_banido(call.from_user.id):
    return
  _, uf, idx_str = call.data.split("_")
  cidade = CIDADES_POR_UF[uf][int(idx_str)]

  sessao = get_sessao(call.from_user.id)
  sessao["uf"] = uf
  sessao["cidade"] = cidade

  if sessao.get("escopo") == "bairros":
    sessao["aguardando"] = "bairro"
    enviar_seguro(
        call.message.chat.id,
        f"🏘️ Cidade *{cidade} - {uf}* selecionada.\nDigite o nome do *Bairro*:",
    )
    return

  sessao["bairro"] = ""
  if sessao.get("modo") == "nav":
    abrir_filtro_categoria_busca(call.message.chat.id, call.from_user.id, sessao)
  else:
    enviar_escolha_tipo_local(call.message.chat.id, f"{cidade} - {uf}")


@bot.callback_query_handler(func=lambda call: call.data.startswith("localtipo_"))
def escolher_local_tipo(call):
  bot.answer_callback_query(call.id)
  if is_banido(call.from_user.id):
    return
  tipo = call.data.replace("localtipo_", "")
  sessao = get_sessao(call.from_user.id)
  sessao["tipo"] = tipo

  markup = types.InlineKeyboardMarkup(row_width=2)
  for plat in PLATAFORMAS:
    markup.add(types.InlineKeyboardButton(plat, callback_data=f"plat_{plat}"))

  bot.send_message(
      call.message.chat.id,
      "🌐 *Aonde você quer adicionar?*",
      parse_mode="Markdown",
      reply_markup=markup,
  )


def solicitar_categoria_ou_user(chat_id: int, uid: int, item: dict):
  sessao = get_sessao(uid)
  tipo = item.get("tipo", "grupo")

  if tipo == "grupo":
    sessao["aguardando"] = "categoria_grupo"
    markup = types.InlineKeyboardMarkup(row_width=2)
    for idx, cat in enumerate(CATEGORIAS_GRUPOS):
      markup.add(
          types.InlineKeyboardButton(
              cat, callback_data=f"catgrp_{item['id']}_{idx}"
          )
      )
    bot.send_message(
        chat_id,
        f"*Categorias*\nEscolha um assunto entre as {len(CATEGORIAS_GRUPOS)} categorias para o *Grupo* ({item['plataforma']}):",
        parse_mode="Markdown",
        reply_markup=markup,
    )
  else:
    sessao["aguardando"] = "categoria_livre"
    rotulo = "Canal" if tipo == "canal" else "Bot"
    bot.send_message(
        chat_id,
        f"🏷️ Digite a *categoria* do seu *{rotulo}* ({item['plataforma']}):\n"
        f"Ex.: _Promoções, Notícias, Automação, Vendas, Finanças..._",
        parse_mode="Markdown",
    )


def solicitar_autor_user(chat_id: int, uid: int, item: dict, username_tg: str = ""):
  sessao = get_sessao(uid)
  if username_tg:
    sessao["aguardando"] = "autor_user"
    bot.send_message(
        chat_id,
        f"👤 *Nome de usuário (@user) obrigatório para moderação*\n"
        f"Seu @usuario atual no Telegram é `{username_tg}` — envie ele ou digite outro @usuario válido.",
        parse_mode="Markdown",
    )
  else:
    sessao["aguardando"] = "autor_nome"
    sugestao_nome = (
        f"\nSeu nome no Telegram é `{item.get('autor_nome')}` — envie ele ou digite seu nome completo."
        if item.get("autor_nome")
        else "\nDigite seu *nome completo* para que o moderador possa identificar você."
    )
    enviar_seguro(
        chat_id,
        f"👤 *Identificação obrigatória para moderação*\n"
        f"Como você não tem `@usuario` configurado, informe seu *nome completo*:{sugestao_nome}",
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("plat_"))
def escolher_plataforma(call):
  bot.answer_callback_query(call.id)
  uid = call.from_user.id
  if is_banido(uid):
    return

  plataforma = call.data.replace("plat_", "")
  sessao = get_sessao(uid)

  item_id = str(uuid.uuid4())[:8]
  username_tg = f"@{call.from_user.username}" if call.from_user.username else ""
  nome_tg = f"{call.from_user.first_name or ''} {call.from_user.last_name or ''}".strip()

  novo_item = {
      "id": item_id,
      "autor_id": uid,
      "autor_user": username_tg,
      "autor_nome": nome_tg,
      "tipo": sessao.get("tipo", "grupo"),
      "plataforma": plataforma,
      "categoria": "",
      "escopo": sessao.get("escopo", "cidades"),
      "uf": sessao.get("uf", ""),
      "cidade": sessao.get("cidade", ""),
      "bairro": sessao.get("bairro", ""),
      "foto_id": None,
      "descricao": "",
      "regra": "",
      "link": "",
      "status": "pendente",
  }
  BANCO_ITENS[item_id] = novo_item
  firebase_db.salvar_item(item_id, novo_item)
  sessao["item_id"] = item_id
  sessao["username_tg_atual"] = username_tg

  solicitar_categoria_ou_user(call.message.chat.id, uid, novo_item)


@bot.callback_query_handler(func=lambda call: call.data.startswith("catgrp_"))
def cb_categoria_grupo(call):
  bot.answer_callback_query(call.id)
  uid = call.from_user.id
  if is_banido(uid):
    return

  _, item_id, idx_str = call.data.split("_")
  item = BANCO_ITENS.get(item_id)
  if not item:
    return

  categoria = CATEGORIAS_GRUPOS[int(idx_str)]
  item["categoria"] = categoria
  firebase_db.salvar_item(item_id, item)
  sessao = get_sessao(uid)
  sessao["item_id"] = item_id

  if not item.get("autor_user") and not item.get("autor_nome"):
    solicitar_autor_user(
        call.message.chat.id, uid, item, sessao.get("username_tg_atual", "")
    )
  elif not item.get("autor_user"):
    solicitar_autor_user(call.message.chat.id, uid, item, "")
  else:
    sessao["aguardando"] = "foto"
    enviar_painel_item(call.message.chat.id, item)
    bot.send_message(
        call.message.chat.id,
        "1️⃣ Envie agora a *imagem ou logo* (ou clique nos botões do painel):",
        parse_mode="Markdown",
    )


def teclado_painel_item(item_id: str):
  markup = types.InlineKeyboardMarkup(row_width=2)
  markup.add(
      types.InlineKeyboardButton(
          "1- Imagem ou logo", callback_data=f"campo_foto_{item_id}"
      ),
      types.InlineKeyboardButton(
          "2- Descrição curta", callback_data=f"campo_desc_{item_id}"
      ),
      types.InlineKeyboardButton(
          "3- Regra curta", callback_data=f"campo_regra_{item_id}"
      ),
      types.InlineKeyboardButton(
          "4- Link do grupo", callback_data=f"campo_link_{item_id}"
      ),
      types.InlineKeyboardButton(
          "5- Editar", callback_data=f"editar_item_{item_id}"
      ),
      types.InlineKeyboardButton(
          "6- Deletar", callback_data=f"deletar_item_{item_id}"
      ),
  )
  markup.add(
      types.InlineKeyboardButton(
          "📤 Enviar para Análise da Moderação",
          callback_data=f"enviar_analise_{item_id}",
      )
  )
  markup.add(types.InlineKeyboardButton("⬅️ Menu Principal", callback_data="voltar_menu"))
  return markup


def enviar_painel_item(chat_id: int, item: dict):
  local = formatar_local(item)

  identificacao_mod = item.get("autor_user") or item.get("autor_nome") or "_Pendente_"

  texto = (
      f"📋 *Dados do seu {item['tipo'].title()} ({item['plataforma']})*\n"
      f"🏷️ *Categoria:* {item.get('categoria') or '_Não definida_'}\n"
      f"📍 *Local:* {local}\n"
      f"👤 *Contato moderação:* {identificacao_mod}\n"
      f"⏳ *Status:* `{item.get('status', 'pendente')}`\n\n"
      f"1️⃣ *Imagem ou logo:* {'✅ Enviada' if item['foto_id'] else '❌ Não enviada'}\n"
      f"2️⃣ *Descrição curta:* {item['descricao'] or '_Não definida_'}\n"
      f"3️⃣ *Regra curta:* {item['regra'] or '_Não definida_'}\n"
      f"4️⃣ *Link:* {item['link'] or '_Não definido_'}"
  )

  enviar_seguro(
      chat_id,
      texto,
      foto_id=item.get("foto_id"),
      reply_markup=teclado_painel_item(item["id"]),
  )


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("enviar_analise_")
)
def cb_enviar_analise(call):
  bot.answer_callback_query(call.id)
  uid = call.from_user.id
  if is_banido(uid):
    return

  item_id = call.data.replace("enviar_analise_", "")
  item = BANCO_ITENS.get(item_id)
  if not item:
    bot.send_message(
        call.message.chat.id,
        "⚠️ Cadastro não encontrado. Inicie novamente pelo menu.",
    )
    return

  identificacao_ok = bool(item.get("autor_user") or item.get("autor_nome"))
  if not identificacao_ok or not item.get("link") or not item.get("categoria"):
    bot.send_message(
        call.message.chat.id,
        "⚠️ Preencha a *categoria*, sua *identificação (@usuario ou nome completo)* e o *4- Link* antes de enviar para análise.",
        parse_mode="Markdown",
    )
    return

  if not item.get("autor_user"):
    item["autor_user"] = "sem_user"

  item["status"] = "pendente"
  firebase_db.salvar_item(item_id, item)
  SESSAO.pop(uid, None)

  enviar_resumo_autor(call.message.chat.id, item)
  for mod_id in MOD_IDS:
    enviar_card_moderacao(mod_id, item)

  bot.send_message(
      call.message.chat.id,
      "📨 *Enviado para análise!* Seu cadastro ficará disponível na busca assim que um moderador aprovar.",
      parse_mode="Markdown",
      reply_markup=teclado_menu_principal(uid),
  )


@bot.callback_query_handler(func=lambda call: call.data.startswith("campo_"))
def selecionar_campo(call):
  bot.answer_callback_query(call.id)
  if is_banido(call.from_user.id):
    return
  _, campo, item_id = call.data.split("_")
  if item_id not in BANCO_ITENS:
    return

  sessao = get_sessao(call.from_user.id)
  sessao["item_id"] = item_id
  sessao["aguardando"] = campo

  prompts = {
      "foto": "1️⃣ Envie a *imagem ou logo* como foto aqui no chat:",
      "desc": "2️⃣ Digite a *descrição curta*:",
      "regra": "3️⃣ Digite a *regra curta*:",
      "link": "4️⃣ Envie o *link* (`https://...` ou `@usuario`):",
  }
  bot.send_message(call.message.chat.id, prompts[campo], parse_mode="Markdown")


@bot.callback_query_handler(func=lambda call: call.data.startswith("editar_item_"))
def editar_item(call):
  bot.answer_callback_query(call.id)
  if is_banido(call.from_user.id):
    return
  item_id = call.data.replace("editar_item_", "")
  item = BANCO_ITENS.get(item_id)
  if not item:
    return

  markup = types.InlineKeyboardMarkup(row_width=2)
  if item.get("tipo") == "grupo":
    markup.add(
        types.InlineKeyboardButton(
            "🏷️ Editar Categoria", callback_data=f"reabrir_catgrp_{item_id}"
        )
    )
  else:
    markup.add(
        types.InlineKeyboardButton(
            "🏷️ Editar Categoria", callback_data=f"campo_catlivre_{item_id}"
        )
    )
  markup.add(
      types.InlineKeyboardButton(
          "✏️ Editar Imagem", callback_data=f"campo_foto_{item_id}"
      ),
      types.InlineKeyboardButton(
          "✏️ Editar Descrição", callback_data=f"campo_desc_{item_id}"
      ),
      types.InlineKeyboardButton(
          "✏️ Editar Regra", callback_data=f"campo_regra_{item_id}"
      ),
      types.InlineKeyboardButton(
          "✏️ Editar Link", callback_data=f"campo_link_{item_id}"
      ),
  )
  bot.send_message(
      call.message.chat.id,
      "5️⃣ *Qual campo você deseja editar?*",
      parse_mode="Markdown",
      reply_markup=markup,
  )


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("reabrir_catgrp_")
)
def cb_reabrir_catgrp(call):
  bot.answer_callback_query(call.id)
  item_id = call.data.replace("reabrir_catgrp_", "")
  item = BANCO_ITENS.get(item_id)
  if not item:
    return
  solicitar_categoria_ou_user(call.message.chat.id, call.from_user.id, item)


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("campo_catlivre_")
)
def cb_campo_catlivre(call):
  bot.answer_callback_query(call.id)
  item_id = call.data.replace("campo_catlivre_", "")
  if item_id not in BANCO_ITENS:
    return
  sessao = get_sessao(call.from_user.id)
  sessao["item_id"] = item_id
  sessao["aguardando"] = "categoria_livre"
  bot.send_message(
      call.message.chat.id,
      "🏷️ Digite a nova *categoria*:",
      parse_mode="Markdown",
  )


@bot.callback_query_handler(func=lambda call: call.data.startswith("deletar_item_"))
def deletar_item(call):
  bot.answer_callback_query(call.id)
  uid = call.from_user.id
  if is_banido(uid):
    return
  item_id = call.data.replace("deletar_item_", "")
  item = BANCO_ITENS.get(item_id)
  if not item:
    return
  if not is_moderador(uid) and item.get("autor_id") != uid:
    bot.answer_callback_query(
        call.id, "Apenas o autor ou um moderador pode deletar.", show_alert=True
    )
    return

  BANCO_ITENS.pop(item_id, None)
  firebase_db.remover_item(item_id)
  SESSAO.pop(uid, None)
  bot.send_message(
      call.message.chat.id,
      "🗑️ *Cadastro deletado com sucesso!*",
      parse_mode="Markdown",
      reply_markup=teclado_menu_principal(uid),
  )


@bot.message_handler(content_types=["photo"])
def receber_foto(message):
  uid = message.from_user.id
  if is_banido(uid):
    return
  sessao = get_sessao(uid)

  if sessao.get("aguardando") == "comprovante_pgto":
    sessao["aguardando"] = None
    tx_id = PAGAMENTOS_PENDENTES.get(uid, "N/A")
    username_fmt = (
        f"@{message.from_user.username}"
        if message.from_user.username
        else "sem_user"
    )
    legenda_comp = (
        f"🧾 COMPROVANTE DE PAGAMENTO (R$ {VALOR_VITALICIO:.2f})\n"
        f"Usuário ID: {uid} ({username_fmt})\n"
        f"TxID: {tx_id}\n\n"
        f"Liberar: /liberar {uid}\n"
        f"Recusar: /recusar {uid}\n"
        f"Banir: /banir {uid}"
    )
    print("ENVIANDO_COMPROVANTE_FOTO_MODS:", MOD_IDS)
    for mod_id in MOD_IDS:
      try:
        bot.send_photo(
            mod_id,
            message.photo[-1].file_id,
            caption=legenda_comp,
        )
      except Exception as e:
        print("ERRO_COMPROVANTE_FOTO_MOD:", mod_id, e)
        continue
    bot.send_message(
        message.chat.id,
        "⏳ *Comprovante recebido!* Aguarde a análise da moderação para liberação do seu acesso.",
        parse_mode="Markdown",
    )
    return

  item_id = sessao.get("item_id")

  if sessao.get("aguardando") == "foto" and item_id in BANCO_ITENS:
    BANCO_ITENS[item_id]["foto_id"] = message.photo[-1].file_id
    BANCO_ITENS[item_id]["status"] = "pendente"
    firebase_db.salvar_item(item_id, BANCO_ITENS[item_id])
    if not BANCO_ITENS[item_id]["descricao"]:
      sessao["aguardando"] = "desc"
      enviar_painel_item(message.chat.id, BANCO_ITENS[item_id])
      bot.send_message(
          message.chat.id,
          "✅ *Imagem/logo salva!* 2️⃣ Agora digite uma *descrição curta*:",
          parse_mode="Markdown",
      )
    else:
      sessao["aguardando"] = None
      enviar_painel_item(message.chat.id, BANCO_ITENS[item_id])
      bot.send_message(
          message.chat.id,
          "✅ *Imagem/logo atualizada!* Toque em *📤 Enviar para Análise da Moderação* quando estiver pronto.",
          parse_mode="Markdown",
      )


@bot.message_handler(content_types=["document"])
def receber_documento(message):
  uid = message.from_user.id
  if is_banido(uid):
    return
  sessao = get_sessao(uid)

  if sessao.get("aguardando") == "comprovante_pgto":
    sessao["aguardando"] = None
    tx_id = PAGAMENTOS_PENDENTES.get(uid, "N/A")
    username_fmt = (
        f"@{message.from_user.username}"
        if message.from_user.username
        else "sem_user"
    )
    legenda_comp = (
        f"🧾 COMPROVANTE DE PAGAMENTO — DOCUMENTO (R$ {VALOR_VITALICIO:.2f})\n"
        f"Usuário ID: {uid} ({username_fmt})\n"
        f"TxID: {tx_id}\n\n"
        f"Liberar: /liberar {uid}\n"
        f"Recusar: /recusar {uid}\n"
        f"Banir: /banir {uid}"
    )
    print("ENVIANDO_COMPROVANTE_DOC_MODS:", MOD_IDS)
    for mod_id in MOD_IDS:
      try:
        bot.send_document(
            mod_id,
            message.document.file_id,
            caption=legenda_comp,
        )
      except Exception as e:
        print("ERRO_COMPROVANTE_DOC_MOD:", mod_id, e)
        continue
    bot.send_message(
        message.chat.id,
        "⏳ *Comprovante recebido!* Aguarde a análise da moderação para liberação do seu acesso.",
        parse_mode="Markdown",
    )


@bot.message_handler(func=lambda m: True, content_types=["text"])
def receber_texto(message):
  uid = message.from_user.id
  if is_banido(uid):
    return

  sessao = get_sessao(uid)
  aguardando = sessao.get("aguardando")
  texto = message.text.strip()

  if aguardando == "bairro":
    sessao["bairro"] = texto.title()
    sessao["aguardando"] = None
    local = f"{sessao['bairro']} — {sessao['cidade']} - {sessao['uf']}"
    if sessao.get("modo") == "nav":
      abrir_filtro_categoria_busca(message.chat.id, uid, sessao)
    else:
      enviar_escolha_tipo_local(message.chat.id, local)
    return

  if aguardando == "busca_categoria_livre":
    sessao["aguardando"] = None
    if texto.lower() in ("todas", "todos", "*"):
      sessao["filtro_categoria"] = ""
    else:
      sessao["filtro_categoria"] = texto
    mostrar_resultados_busca(message.chat.id, uid, sessao)
    return

  item_id = sessao.get("item_id")
  if not aguardando or item_id not in BANCO_ITENS:
    return

  item = BANCO_ITENS[item_id]

  if aguardando == "categoria_livre":
    if len(texto) < 2:
      bot.send_message(
          message.chat.id,
          "⚠️ Digite uma *categoria* válida (ex.: _Promoções, Notícias, Bots úteis_).",
          parse_mode="Markdown",
      )
      return
    item["categoria"] = texto.title()
    item["status"] = "pendente"
    firebase_db.salvar_item(item_id, item)
    if not item.get("autor_user") and not item.get("autor_nome"):
      solicitar_autor_user(
          message.chat.id, uid, item, sessao.get("username_tg_atual", "")
      )
    elif not item.get("autor_user"):
      solicitar_autor_user(message.chat.id, uid, item, "")
    else:
      sessao["aguardando"] = None
      enviar_painel_item(message.chat.id, item)
    return

  if aguardando == "autor_nome":
    if len(texto) < 3:
      bot.send_message(
          message.chat.id,
          "⚠️ Digite um *nome completo* válido (pelo menos 3 letras).",
          parse_mode="Markdown",
      )
      return
    item["autor_nome"] = texto
    if not item.get("autor_user"):
      item["autor_user"] = "sem_user"
    firebase_db.salvar_item(item_id, item)
    sessao["aguardando"] = "foto"
    enviar_painel_item(message.chat.id, item)
    bot.send_message(
        message.chat.id,
        "1️⃣ Agora envie a *imagem ou logo* (ou clique nos botões do painel):",
        parse_mode="Markdown",
    )
    return

  if aguardando == "autor_user":
    user_fmt = normalizar_username(texto)
    if not user_fmt:
      bot.send_message(
          message.chat.id,
          "⚠️ Informe um *@usuario* válido (ex.: `@seunome`) sem espaços.",
          parse_mode="Markdown",
      )
      return
    item["autor_user"] = user_fmt
    firebase_db.salvar_item(item_id, item)
    sessao["aguardando"] = "foto"
    enviar_painel_item(message.chat.id, item)
    bot.send_message(
        message.chat.id,
        "1️⃣ Agora envie a *imagem ou logo* (ou clique nos botões do painel):",
        parse_mode="Markdown",
    )
    return

  item["status"] = "pendente"

  if aguardando == "desc":
    item["descricao"] = texto
    firebase_db.salvar_item(item_id, item)
    if not item["regra"]:
      sessao["aguardando"] = "regra"
      enviar_painel_item(message.chat.id, item)
      bot.send_message(
          message.chat.id,
          "3️⃣ Agora digite uma *regra curta*:",
          parse_mode="Markdown",
      )
    else:
      sessao["aguardando"] = None
      enviar_painel_item(message.chat.id, item)

  elif aguardando == "regra":
    item["regra"] = texto
    firebase_db.salvar_item(item_id, item)
    if not item["link"]:
      sessao["aguardando"] = "link"
      enviar_painel_item(message.chat.id, item)
      bot.send_message(
          message.chat.id,
          "4️⃣ Agora envie o *link* (`https://...` ou `@usuario`):",
          parse_mode="Markdown",
      )
    else:
      sessao["aguardando"] = None
      enviar_painel_item(message.chat.id, item)

  elif aguardando == "link":
    item["link"] = texto
    firebase_db.salvar_item(item_id, item)
    sessao["aguardando"] = None
    enviar_painel_item(message.chat.id, item)


if __name__ == "__main__":
  print("Aguardando estabilização de instância anterior...")
  time.sleep(4)
  print("Bot iniciado e aguardando mensagens...")
  while True:
    try:
      bot.infinity_polling(
          skip_pending=True, timeout=20, long_polling_timeout=20
      )
    except Exception as e:
      print("AVISO_POLLING:", e)
      time.sleep(5)