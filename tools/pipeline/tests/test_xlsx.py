import pathlib
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import xlsx  # noqa: E402
from make_fixture import criar_xlsx  # noqa: E402


class LeitorXlsx(unittest.TestCase):
    def test_texto_inline_numero_e_celula_vazia_no_meio(self):
        with tempfile.TemporaryDirectory() as d:
            caminho = pathlib.Path(d) / "a.xlsx"
            criar_xlsx(caminho, [["CNPJ", None, "PREÇO"], ["123", "x", 7.19]])
            linhas = xlsx.ler_linhas(caminho)
        self.assertEqual(linhas[0], ["CNPJ", "", "PREÇO"])
        self.assertEqual(linhas[1], ["123", "x", "7.19"])

    def test_texto_compartilhado(self):
        with tempfile.TemporaryDirectory() as d:
            caminho = pathlib.Path(d) / "b.xlsx"
            criar_xlsx(caminho, [["CIDADE", "UF"], ["SOBRAL", "CE"], ["SOBRAL", "CE"]], compartilhadas=True)
            linhas = xlsx.ler_linhas(caminho)
        self.assertEqual(linhas, [["CIDADE", "UF"], ["SOBRAL", "CE"], ["SOBRAL", "CE"]])

    def test_aceita_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            caminho = pathlib.Path(d) / "c.xlsx"
            criar_xlsx(caminho, [["A", "B"]])
            dados = caminho.read_bytes()
        self.assertEqual(xlsx.ler_linhas(dados), [["A", "B"]])


if __name__ == "__main__":
    unittest.main()
