import os
import requests

DB_URL = os.getenv("FIREBASE_DB_URL", "").rstrip("/")
DB_SECRET = os.getenv("FIREBASE_DB_SECRET", "").strip()


def _url(caminho: str) -> str:
  caminho_limpo = caminho.strip("/")
  base = f"{DB_URL}/{caminho_limpo}.json"
  if DB_SECRET:
    return f"{base}?auth={DB_SECRET}"
  return base


def firebase_ativo() -> bool:
  return bool(DB_URL)


def carregar_tudo() -> dict:
  if not firebase_ativo():
    return {
        "itens": {},
        "vitalicios": set(),
        "banidos": set(),
        "pagamentos": {},
    }

  try:
    resp = requests.get(_url(""), timeout=15)
    resp.raise_for_status()
    dados = resp.json() or {}
  except Exception as e:
    print(f"[Firebase] Aviso ao carregar dados iniciais: {e}")
    dados = {}

  itens_raw = dados.get("itens") or {}
  vitalicios_raw = dados.get("vitalicios") or {}
  banidos_raw = dados.get("banidos") or {}
  pagamentos_raw = dados.get("pagamentos") or {}

  vitalicios = {
      int(k) for k, v in vitalicios_raw.items() if str(k).isdigit() and v
  }
  banidos = {int(k) for k, v in banidos_raw.items() if str(k).isdigit() and v}
  pagamentos = {
      int(k): str(v) for k, v in pagamentos_raw.items() if str(k).isdigit() and v
  }

  return {
      "itens": itens_raw if isinstance(itens_raw, dict) else {},
      "vitalicios": vitalicios,
      "banidos": banidos,
      "pagamentos": pagamentos,
  }


def salvar_item(item_id: str, item_data: dict):
  if not firebase_ativo():
    return
  try:
    requests.put(_url(f"itens/{item_id}"), json=item_data, timeout=10)
  except Exception as e:
    print(f"[Firebase] Erro ao salvar item {item_id}: {e}")


def remover_item(item_id: str):
  if not firebase_ativo():
    return
  try:
    requests.delete(_url(f"itens/{item_id}"), timeout=10)
  except Exception as e:
    print(f"[Firebase] Erro ao remover item {item_id}: {e}")


def definir_vitalicio(uid: int, ativo: bool = True):
  if not firebase_ativo():
    return
  try:
    if ativo:
      requests.put(_url(f"vitalicios/{uid}"), json=True, timeout=10)
    else:
      requests.delete(_url(f"vitalicios/{uid}"), timeout=10)
  except Exception as e:
    print(f"[Firebase] Erro ao atualizar vitalicio {uid}: {e}")


def definir_banido(uid: int, banido: bool = True):
  if not firebase_ativo():
    return
  try:
    if banido:
      requests.put(_url(f"banidos/{uid}"), json=True, timeout=10)
    else:
      requests.delete(_url(f"banidos/{uid}"), timeout=10)
  except Exception as e:
    print(f"[Firebase] Erro ao atualizar banido {uid}: {e}")


def salvar_pagamento_pendente(uid: int, tx_id: str | None):
  if not firebase_ativo():
    return
  try:
    if tx_id:
      requests.put(_url(f"pagamentos/{uid}"), json=tx_id, timeout=10)
    else:
      requests.delete(_url(f"pagamentos/{uid}"), timeout=10)
  except Exception as e:
    print(f"[Firebase] Erro ao atualizar pagamento {uid}: {e}")