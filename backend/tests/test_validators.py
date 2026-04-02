import unittest

from utils.validators import is_valid_domain, normalize_domain, normalize_if_valid


class TestValidators(unittest.TestCase):
    def test_normalize_domain_from_https_www_url(self) -> None:
        # Arrange
        raw_input = "https://www.nia.nic.in/"

        # Act
        normalized_domain = normalize_domain(raw_input)

        # Assert
        self.assertEqual(normalized_domain, "nia.nic.in")

    def test_normalize_domain_from_http_path_url(self) -> None:
        # Arrange
        raw_input = "http://google.com/test"

        # Act
        normalized_domain = normalize_domain(raw_input)

        # Assert
        self.assertEqual(normalized_domain, "google.com")

    def test_normalize_domain_from_markdown_link(self) -> None:
        # Arrange
        raw_input = "[www.example.com](http://www.example.com)"

        # Act
        normalized_domain = normalize_domain(raw_input)

        # Assert
        self.assertEqual(normalized_domain, "example.com")

    def test_invalid_input_remains_invalid(self) -> None:
        # Arrange
        raw_input = "not a valid domain"

        # Act
        normalized_domain = normalize_domain(raw_input)
        normalized_if_valid = normalize_if_valid(raw_input)

        # Assert
        self.assertFalse(is_valid_domain(normalized_domain))
        self.assertIsNone(normalized_if_valid)


if __name__ == "__main__":
    unittest.main()
