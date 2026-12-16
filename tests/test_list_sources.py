import unittest

from src.tools.list_sources import list_sources


class ListSourcesTests(unittest.TestCase):
    def test_returns_all_sources_with_only_id_and_name(self) -> None:
        self.assertEqual(
            list_sources(),
            [
                {"id": "diario_do_nordeste", "name": "Diário do Nordeste"},
                {"id": "g1_ce", "name": "G1 Ceará"},
                {"id": "g1", "name": "G1"},
                {"id": "folha_spaulo", "name": "Folha de S.Paulo"},
                {"id": "metropoles", "name": "Metrópoles"},
                {"id": "cnn_brasil", "name": "CNN Brasil"},
                {"id": "valor_economico", "name": "Valor Econômico"},
                {"id": "infomoney", "name": "InfoMoney"},
            ],
        )


if __name__ == "__main__":
    unittest.main()
