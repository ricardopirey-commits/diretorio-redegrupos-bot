import json
import os
import unicodedata
import urllib.request

CACHE_FILE = "municipios_ibge.json"

UFS_BRASIL = [
    "AC",
    "AL",
    "AP",
    "AM",
    "BA",
    "CE",
    "DF",
    "ES",
    "GO",
    "MA",
    "MT",
    "MS",
    "MG",
    "PA",
    "PB",
    "PR",
    "PE",
    "PI",
    "RJ",
    "RN",
    "RS",
    "RO",
    "RR",
    "SC",
    "SP",
    "SE",
    "TO",
]


def remover_acentos(texto: str) -> str:
  return "".join(
      c
      for c in unicodedata.normalize("NFD", texto)
      if unicodedata.category(c) != "Mn"
  )


def carregar_cidades_por_uf() -> dict[str, list[str]]:
  if os.path.exists(CACHE_FILE):
    with open(CACHE_FILE, "r", encoding="utf-8") as f:
      return json.load(f)

  url = "https://servicodados.ibge.gov.br/api/v1/localidades/municipios?orderBy=nome"
  req = urllib.request.urlopen(url, timeout=15)
  dados = json.loads(req.read().decode("utf-8"))

  mapa = {uf: [] for uf in UFS_BRASIL}
  for item in dados:
    try:
      uf = item["microrregiao"]["mesorregiao"]["UF"]["sigla"]
      nome = item["nome"]
      if uf in mapa:
        mapa[uf].append(nome)
    except (KeyError, TypeError):
      continue

  for uf in mapa:
    mapa[uf].sort(key=lambda x: remover_acentos(x).lower())

  with open(CACHE_FILE, "w", encoding="utf-8") as f:
    json.dump(mapa, f, ensure_ascii=False)

  return mapa