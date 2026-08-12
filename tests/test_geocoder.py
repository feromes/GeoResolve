from pathlib import Path
import unittest

from georesolve.geocoder import AddressGeocoder, normalize_text


FIXTURE = Path(__file__).parent / "fixtures" / "addresses.csv"


class NormalizeTextTest(unittest.TestCase):
    def test_removes_accents_and_standardizes_street_prefix(self):
        self.assertEqual(normalize_text("Rua São Caetano"), "r sao caetano")


class AddressGeocoderTest(unittest.TestCase):
    def setUp(self):
        self.geocoder = AddressGeocoder(FIXTURE)

    def test_finds_address_with_full_cep(self):
        result = self.geocoder.search("Rua São Caetano, 13 - 01104-001", limit=1)[0]
        self.assertEqual(result["sqlc"], "001")

    def test_handles_abbreviated_street(self):
        result = self.geocoder.search("Av Paulista 1578", limit=1)[0]
        self.assertEqual(result["sqlc"], "002")

    def test_rejects_empty_query(self):
        with self.assertRaises(ValueError):
            self.geocoder.search("  ")

    def test_handles_inverted_order(self):
        result = self.geocoder.search("1578 Avenida Paulista", limit=1)[0]
        self.assertEqual(result["sqlc"], "002")


if __name__ == "__main__":
    unittest.main()
