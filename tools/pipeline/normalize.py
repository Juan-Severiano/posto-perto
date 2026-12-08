"""Transforma a linha crua da ANP em registro limpo."""
import datetime as dt
import re
import unicodedata

import config


def sem_acento(texto) -> str:
    return unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode("ascii")


def chave(texto) -> str:
    """Forma de comparação: sem acento, maiúscula, espaços simples."""
    return re.sub(r"\s+", " ", sem_acento(texto)).strip().upper()


def cnpj(valor) -> str:
    digitos = re.sub(r"\D", "", str(valor or ""))
    return digitos.zfill(14) if digitos else ""


def preco(valor):
    texto = str(valor or "").strip().replace(",", ".")
    try:
        return round(float(texto), 3)
    except ValueError:
        return None


def data_coleta(valor):
    """Aceita o serial do Excel (46356) ou dd/mm/aaaa. Devolve AAAA-MM-DD."""
    texto = str(valor or "").strip()
    if re.fullmatch(r"\d+(\.\d+)?", texto):
        return (dt.date(1899, 12, 30) + dt.timedelta(days=int(float(texto)))).isoformat()
    m = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", texto)
    if m:
        return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    return None


_SUFIXO_SOCIETARIO = re.compile(r"\s+(LTDA|EIRELI|ME|EPP|S/A|S A|SA|S\.A\.)\s*$")
_TEM_VOGAL = re.compile(r"[aeiouAEIOUáéíóúâêôãõÁÉÍÓÚÂÊÔÃÕ]")


def caixa_titulo(texto) -> str:
    """Caixa de título em pt-BR: partículas em minúscula, siglas curtas sem vogal em maiúscula."""
    palavras = []
    for i, p in enumerate(str(texto or "").split()):
        baixo = p.lower()
        if i > 0 and baixo in config.PARTICULAS:
            palavras.append(baixo)
        elif len(p) <= 3 and p.isalpha() and not _TEM_VOGAL.search(p):
            palavras.append(p.upper())
        else:
            palavras.append(p[:1].upper() + p[1:].lower())
    return " ".join(palavras)


def nome_exibicao(fantasia, razao) -> str:
    f = str(fantasia or "").strip()
    if f and f != "." and re.search(r"[A-Za-z]", f):
        return caixa_titulo(f)
    r = str(razao or "").strip()
    while True:
        novo = _SUFIXO_SOCIETARIO.sub("", r)
        if novo == r:
            break
        r = novo
    return caixa_titulo(r) or "Posto sem nome"


def nome_cidade(valor) -> str:
    texto = chave(valor)
    if texto in config.CIDADES_ACENTO:
        return config.CIDADES_ACENTO[texto]
    partes = []
    for p in caixa_titulo(texto).split():
        partes.append(config.TOKENS_ACENTO.get(p.upper(), p))
    return " ".join(partes)


def slug(texto) -> str:
    return re.sub(r"[^a-z0-9]+", "-", sem_acento(texto).lower()).strip("-")


def cidade_id(nome: str, uf: str) -> str:
    return f"{slug(nome)}-{uf.lower()}"


def endereco(rua, numero) -> str:
    base = caixa_titulo(rua)
    num = str(numero or "").strip()
    if num.upper() in ("S/N", "SN"):
        num = "s/n"
    return f"{base}, {num}" if num else base


def bandeira(valor) -> str:
    k = chave(valor)
    return config.BANDEIRAS_EXIBICAO.get(k) or caixa_titulo(str(valor or "").strip()) or "Sem bandeira"


def uf_do_estado(valor) -> str:
    return config.UF_POR_ESTADO.get(chave(valor), "")


def normalizar(reg: dict, ufs) -> tuple:
    """(registro, motivo). Registro é None quando a linha sai; motivo diz por quê."""
    sigla = uf_do_estado(reg.get("ESTADO"))
    if not sigla:
        return None, "estado-desconhecido"
    if sigla not in ufs:
        return None, "fora-das-ufs"
    produto = config.PRODUTOS.get(chave(reg.get("PRODUTO")))
    if produto is None:
        return None, "produto-fora-do-escopo"
    c = cnpj(reg.get("CNPJ"))
    if len(re.sub(r"\D", "", c)) < 10:
        return None, "cnpj-invalido"
    p = preco(reg.get("PRECO DE REVENDA"))
    if p is None or p <= 0 or p > config.PRECO_MAXIMO_LITRO:
        return None, "preco-suspeito"
    coleta = data_coleta(reg.get("DATA DA COLETA"))
    if coleta is None:
        return None, "data-invalida"
    cidade = nome_cidade(reg.get("MUNICIPIO"))
    return {
        "cnpj": c,
        "nome": nome_exibicao(reg.get("FANTASIA"), reg.get("RAZAO")),
        "razao": caixa_titulo(re.sub(r"\s+(LTDA|EIRELI|ME|EPP|S/A|SA)\s*$", "", str(reg.get("RAZAO") or "").strip())),
        "endereco": endereco(reg.get("ENDERECO"), reg.get("NUMERO")),
        "rua": caixa_titulo(reg.get("ENDERECO")),
        "numero": str(reg.get("NUMERO") or "").strip(),
        "bairro": caixa_titulo(reg.get("BAIRRO")),
        "cidade": cidade,
        "cidade_id": cidade_id(cidade, sigla),
        "uf": sigla,
        "bandeiraAnp": chave(reg.get("BANDEIRA")),
        "bandeira": bandeira(reg.get("BANDEIRA")),
        "produto": produto,
        "preco": p,
        "coleta": coleta,
    }, None
