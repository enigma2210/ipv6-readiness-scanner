import tempfile
import unittest
from pathlib import Path

from input_handler import collect_domains, load_domains_from_file


class TestInputHandler(unittest.TestCase):
    def test_collect_domains_normalizes_and_deduplicates(self) -> None:
        # Arrange
        # Act
        collected_domains = collect_domains(
            single_domain=" Example.COM ",
            domain_list=["example.com", "github.com", "GITHUB.com"],
        )

        # Assert
        self.assertEqual(collected_domains, ["example.com", "github.com"])

    def test_load_domains_from_file_ignores_comments(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp_dir:
            domains_file = Path(tmp_dir) / "domains.txt"
            domains_file.write_text("example.com\n# comment\n github.com \n", encoding="utf-8")

            # Act
            loaded_domains = load_domains_from_file(str(domains_file))

            # Assert
            self.assertEqual(loaded_domains, ["example.com", "github.com"])


if __name__ == "__main__":
    unittest.main()
