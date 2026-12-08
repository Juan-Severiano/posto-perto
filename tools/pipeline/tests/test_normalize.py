import pathlib
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import normalize as n  # noqa: E402


def linha(**kw):
    base = {
        "CNPJ": "8220930000162", "RAZAO": "CODEPE COMBUSTIVEIS LTDA", "FANTASIA": "CODEPE",
        "ENDERECO": "RUA DOMINGOS CALAZANS", "NUMERO": "518", "BAIRRO": "TRIANGULO",
        "MUNICIPIO": "JUAZEIRO DO NORTE", "ESTADO": "CEARA", "BANDEIRA": "VIBRA",
        "PRODUTO": "GASOLINA COMUM", "PRECO DE REVENDA": "6.79", "DATA DA COLETA": "46356",
    }
    base.update(kw)
    return base


class Normalizacao(unittest.TestCase):
    def test_cnpj_com_zeros_a_esquerda(self):
        self.assertEqual(n.cnpj("198451000185"), "00198451000185")
        self.assertEqual(n.cnpj("8220930000162"), "08220930000162")

    def test_preco_com_virgula_ou_ponto(self):
        self.assertEqual(n.preco("7,19"), 7.19)
        self.assertEqual(n.preco("7.19"), 7.19)
        self.assertIsNone(n.preco("x"))

    def test_data_serial_do_excel_e_dd_mm_aaaa(self):
        self.assertEqual(n.data_coleta("46356"), "2026-11-30")
        self.assertEqual(n.data_coleta("01/12/2026"), "2026-12-01")
        self.assertIsNone(n.data_coleta(""))

    def test_caixa_de_titulo_com_particulas(self):
        self.assertEqual(n.caixa_titulo("COMERCIO DE PETROLEO COLORADO"), "Comercio de Petroleo Colorado")
        self.assertEqual(n.caixa_titulo("RUA DOUTOR PERGENTINO MAIA"), "Rua Doutor Pergentino Maia")

    def test_nome_cai_para_razao_quando_fantasia_e_ponto(self):
        self.assertEqual(n.nome_exibicao(".", "COMERCIO DE PETROLEO COLORADO LTDA"), "Comercio de Petroleo Colorado")

    def test_nome_com_sigla_sem_vogal_fica_maiuscula(self):
        self.assertEqual(n.nome_exibicao("TRR COLORADO", "X LTDA"), "TRR Colorado")

    def test_cidade_com_acento_que_a_anp_nao_traz(self):
        self.assertEqual(n.nome_cidade("ICO"), "Icó")
        self.assertEqual(n.nome_cidade("CRATEUS"), "Crateús")
        self.assertEqual(n.nome_cidade("SAO GONCALO DO AMARANTE"), "São Gonçalo do Amarante")
        self.assertEqual(n.nome_cidade("JUAZEIRO DO NORTE"), "Juazeiro do Norte")

    def test_endereco_com_numero_e_sem_numero(self):
        self.assertEqual(n.endereco("RUA DOMINGOS CALAZANS", "518"), "Rua Domingos Calazans, 518")
        self.assertEqual(n.endereco("RUA X", "S/N"), "Rua X, s/n")
        self.assertEqual(n.endereco("RUA X", ""), "Rua X")

    def test_bandeira_com_nome_de_exibicao(self):
        self.assertEqual(n.bandeira("VIBRA"), "Petrobras")
        self.assertEqual(n.bandeira("BRANCA"), "Bandeira branca")

    def test_linha_boa_vira_registro(self):
        reg, motivo = n.normalizar(linha(), ("CE",))
        self.assertIsNone(motivo)
        self.assertEqual(reg["produto"], "gasolina")
        self.assertEqual(reg["cidade_id"], "juazeiro-do-norte-ce")
        self.assertEqual(reg["preco"], 6.79)
        self.assertEqual(reg["coleta"], "2026-11-30")
        self.assertEqual(reg["bandeira"], "Petrobras")

    def test_motivos_de_descarte(self):
        self.assertEqual(n.normalizar(linha(PRODUTO="GLP"), ("CE",))[1], "produto-fora-do-escopo")
        self.assertEqual(n.normalizar(linha(ESTADO="SAO PAULO"), ("CE",))[1], "fora-das-ufs")
        self.assertEqual(n.normalizar(linha(ESTADO="NARNIA"), ("CE",))[1], "estado-desconhecido")
        self.assertEqual(n.normalizar(linha(**{"PRECO DE REVENDA": "0"}), ("CE",))[1], "preco-suspeito")
        self.assertEqual(n.normalizar(linha(**{"PRECO DE REVENDA": "99"}), ("CE",))[1], "preco-suspeito")
        self.assertEqual(n.normalizar(linha(**{"DATA DA COLETA": "lixo"}), ("CE",))[1], "data-invalida")


if __name__ == "__main__":
    unittest.main()
