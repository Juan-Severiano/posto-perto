"""Configuração do pipeline da ANP. Nada aqui é segredo."""

PAGINA_ANP = (
    "https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/"
    "levantamento-de-precos-de-combustiveis-ultimas-semanas-pesquisadas"
)
USER_AGENT = "posto-perto-pipeline/0.1 (+https://github.com/Juan-Severiano/posto-perto)"
TIMEOUT_S = 30
TENTATIVAS = 3
ESPERAS_S = (5, 15, 45)

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OVERPASS_URL = "https://overpass-api.de/api/interpreter"
PAUSA_NOMINATIM_S = 1.1

UFS_PADRAO = ("CE",)
RAIO_BUSCA_OSM_M = 700          # consulta de postos do OSM em volta do ponto do posto (Overpass)
LIMITE_BUSCA_OSM = 30           # resultados por busca no Photon, perto do ponto

# Encaixe do posto da ANP num posto do OSM (ver .spec/03-pipeline.md)
RAIO_POSTO_M = {"house": 250, "street": 600, "district": 1500}
RAIO_CASA_EXATA_M = 80
PONTUACAO_MINIMA = 1.0
PONTOS_MARCA = 3.0
PENALIDADE_POR_100M = 0.2       # -1 a cada 500 m: a distância desempata, não veta

PRECO_MAXIMO_LITRO = 20.0

PRODUTOS = {
    "GASOLINA COMUM": "gasolina",
    "GASOLINA ADITIVADA": "gasolina_aditivada",
    "ETANOL": "etanol",
    "DIESEL S10": "diesel_s10",
    "DIESEL S500": "diesel_s500",
    "GNV": "gnv",
}

# Nome da bandeira como a ANP escreve -> como o app exibe
BANDEIRAS_EXIBICAO = {
    "VIBRA": "Petrobras",
    "RAIZEN": "Shell",
    "IPIRANGA": "Ipiranga",
    "ALE": "ALE",
    "BRANCA": "Bandeira branca",
    "SP": "SP",
}

# Palavras que aparecem no nome do OSM para confirmar a bandeira
APELIDOS_BANDEIRA = {
    "VIBRA": ["petrobras", "br", "vibra"],
    "RAIZEN": ["shell", "raizen"],
    "IPIRANGA": ["ipiranga"],
    "ALE": ["ale"],
    "BRANCA": [],
    "SP": ["sp"],
}

# Palavras que não ajudam a reconhecer um posto pelo nome
PALAVRAS_GENERICAS = {
    "posto", "postos", "comercio", "combustivel", "combustiveis",
    "derivados", "petroleo", "auto", "servicos", "ltda",
}

PARTICULAS = {"de", "da", "do", "das", "dos", "e"}

# Palavras de via que não servem para casar o nome da rua
PALAVRAS_DE_VIA = {
    "RUA", "AVENIDA", "AV", "R", "DOS", "DAS", "DO", "DA", "DE", "E",
    "TRAVESSA", "TV", "ESTRADA", "RODOVIA", "BR", "PRACA", "PC", "ALAMEDA",
    "BECO", "VILA", "SITIO", "FAZENDA", "LOTEAMENTO", "CONJUNTO", "CONJ",
    "DISTRITO",
}

# Acentos que a ANP não traz (ela escreve tudo em maiúsculas sem acento)
CIDADES_ACENTO = {
    "ICO": "Icó",
    "CRATEUS": "Crateús",
    "QUIXADA": "Quixadá",
    "CANINDE": "Canindé",
}
TOKENS_ACENTO = {"SAO": "São", "JOAO": "João", "GONCALO": "Gonçalo"}

# Estado como a ANP escreve (sem acento, maiúsculas) -> sigla
UF_POR_ESTADO = {
    "ACRE": "AC", "ALAGOAS": "AL", "AMAPA": "AP", "AMAZONAS": "AM",
    "BAHIA": "BA", "CEARA": "CE", "DISTRITO FEDERAL": "DF",
    "ESPIRITO SANTO": "ES", "GOIAS": "GO", "MARANHAO": "MA",
    "MATO GROSSO": "MT", "MATO GROSSO DO SUL": "MS", "MINAS GERAIS": "MG",
    "PARA": "PA", "PARAIBA": "PB", "PARANA": "PR", "PERNAMBUCO": "PE",
    "PIAUI": "PI", "RIO DE JANEIRO": "RJ", "RIO GRANDE DO NORTE": "RN",
    "RIO GRANDE DO SUL": "RS", "RONDONIA": "RO", "RORAIMA": "RR",
    "SANTA CATARINA": "SC", "SAO PAULO": "SP", "SERGIPE": "SE",
    "TOCANTINS": "TO",
}
UF_NOME = {sigla: nome for nome, sigla in (
    ("Acre", "AC"), ("Alagoas", "AL"), ("Amapá", "AP"), ("Amazonas", "AM"),
    ("Bahia", "BA"), ("Ceará", "CE"), ("Distrito Federal", "DF"),
    ("Espírito Santo", "ES"), ("Goiás", "GO"), ("Maranhão", "MA"),
    ("Mato Grosso", "MT"), ("Mato Grosso do Sul", "MS"), ("Minas Gerais", "MG"),
    ("Pará", "PA"), ("Paraíba", "PB"), ("Paraná", "PR"), ("Pernambuco", "PE"),
    ("Piauí", "PI"), ("Rio de Janeiro", "RJ"), ("Rio Grande do Norte", "RN"),
    ("Rio Grande do Sul", "RS"), ("Rondônia", "RO"), ("Roraima", "RR"),
    ("Santa Catarina", "SC"), ("São Paulo", "SP"), ("Sergipe", "SE"),
    ("Tocantins", "TO"))}
