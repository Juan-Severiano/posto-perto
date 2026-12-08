"""Acha, baixa e lê a planilha semanal de revendas da ANP.

Os nomes dos arquivos não seguem um padrão fixo (ver .spec/02-dados-anp.md),
então o link vem sempre da página, nunca montado à mão.
Só GET: o gov.br responde 403 para HEAD.
"""
import datetime as dt
import html as html_lib
import re
import time
import urllib.error
import urllib.request

import config
from normalize import sem_acento

HREF_REVENDAS = re.compile(r'href="([^"]*revendas_lpc[^"]*?\.xlsx)"', re.IGNORECASE)
DATAS_NO_NOME = re.compile(r"(\d{4})[-_](\d{1,2})[-_](\d{1,2})")


def intervalo_do_nome(url: str):
    """(início, fim) da semana, lidos do nome do arquivo."""
    nome = url.rsplit("/", 1)[-1]
    datas = [dt.date(int(a), int(m), int(d)) for a, m, d in DATAS_NO_NOME.findall(nome)]
    if len(datas) < 2:
        raise ValueError(f"nome sem duas datas: {nome}")
    return datas[0], datas[1]


def semanas_da_pagina(texto: str) -> list:
    """Lista de (início, fim, url) das revendas, da mais antiga para a mais nova."""
    vistos = {}
    for m in HREF_REVENDAS.finditer(texto):
        url = html_lib.unescape(m.group(1))
        if url.startswith("/"):
            url = "https://www.gov.br" + url
        try:
            inicio, fim = intervalo_do_nome(url)
        except ValueError:
            continue
        vistos.setdefault(fim, (inicio, fim, url))
    return [vistos[k] for k in sorted(vistos)]


def baixar(url: str) -> bytes:
    ultimo = None
    for i in range(config.TENTATIVAS):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": config.USER_AGENT})
            with urllib.request.urlopen(req, timeout=config.TIMEOUT_S) as r:
                return r.read()
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            ultimo = e
            if i < config.TENTATIVAS - 1:
                time.sleep(config.ESPERAS_S[min(i, len(config.ESPERAS_S) - 1)])
    raise RuntimeError(f"falha ao baixar {url}: {ultimo}")


def _cabecalho_normalizado(celulas) -> list:
    return [re.sub(r"\s+", " ", sem_acento(c)).strip().upper() for c in celulas]


def registros(linhas: list) -> list:
    """Cada linha de dados vira um dict com as chaves do cabeçalho, sem acento."""
    cab = None
    inicio = 0
    for i, linha in enumerate(linhas):
        norm = _cabecalho_normalizado(linha)
        if "CNPJ" in norm:
            cab, inicio = norm, i + 1
            break
    if cab is None:
        raise ValueError("cabeçalho sem a coluna CNPJ")
    saida = []
    for linha in linhas[inicio:]:
        if not any(c.strip() for c in linha):
            continue
        saida.append({cab[j]: (linha[j] if j < len(linha) else "") for j in range(len(cab)) if cab[j]})
    return saida
