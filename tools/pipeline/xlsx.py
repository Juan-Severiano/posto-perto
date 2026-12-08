"""Leitor mínimo de .xlsx, só com a biblioteca padrão.

Devolve as linhas da primeira aba como listas de texto. Células vazias
no meio da linha viram "" na posição certa (a referência r="C9" manda).
"""
import io
import re
import xml.etree.ElementTree as ET
import zipfile

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
NS_REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
NS_PKG = "{http://schemas.openxmlformats.org/package/2006/relationships}"
_REF = re.compile(r"([A-Z]+)(\d+)")


def _coluna(letras: str) -> int:
    n = 0
    for ch in letras:
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def _texto_inline(celula) -> str:
    return "".join(t.text or "" for t in celula.iter(NS + "t"))


def _caminho_primeira_aba(z: zipfile.ZipFile) -> str:
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    alvos = {r.get("Id"): r.get("Target") for r in rels.findall(NS_PKG + "Relationship")}
    aba = wb.find(NS + "sheets").find(NS + "sheet")
    alvo = alvos[aba.get(NS_REL + "id")].lstrip("/")
    return alvo if alvo.startswith("xl/") else "xl/" + alvo


def ler_linhas(origem) -> list:
    """origem: caminho do arquivo ou bytes do .xlsx."""
    arquivo = io.BytesIO(origem) if isinstance(origem, (bytes, bytearray)) else origem
    with zipfile.ZipFile(arquivo) as z:
        compartilhadas = []
        if "xl/sharedStrings.xml" in z.namelist():
            raiz_ss = ET.fromstring(z.read("xl/sharedStrings.xml"))
            compartilhadas = [_texto_inline(si) for si in raiz_ss.findall(NS + "si")]
        raiz = ET.fromstring(z.read(_caminho_primeira_aba(z)))

    linhas = []
    for linha in raiz.iter(NS + "row"):
        valores = {}
        ultimo = -1
        for c in linha.findall(NS + "c"):
            ref = c.get("r")
            if ref:
                idx = _coluna(_REF.match(ref).group(1))
            else:
                idx = ultimo + 1
            ultimo = max(ultimo, idx)
            tipo = c.get("t")
            v = c.find(NS + "v")
            if tipo == "s" and v is not None:
                valor = compartilhadas[int(v.text)]
            elif tipo == "inlineStr":
                valor = _texto_inline(c)
            else:
                valor = (v.text or "") if v is not None else ""
            valores[idx] = valor
        linhas.append([valores.get(i, "") for i in range(max(valores) + 1)] if valores else [])
    return linhas
