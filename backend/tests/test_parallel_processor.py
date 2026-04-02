import unittest
from unittest.mock import MagicMock

from analyzer import IPv6DNSReadinessAnalyzer
from dns_resolver import DNSQueryResult, DNSStatus
from parallel_processor import process_domains_in_parallel


class TestParallelProcessor(unittest.TestCase):
    def test_parallel_processing_preserves_input_order(self) -> None:
        # Arrange
        resolver = MagicMock()
        resolver.resolve.side_effect = [
            DNSQueryResult(status=DNSStatus.FOUND, data=["2001:db8::1"]),
            DNSQueryResult(status=DNSStatus.FOUND, data=["10 mx.alpha.example"]),
            DNSQueryResult(status=DNSStatus.NOT_FOUND, data=[]),
            DNSQueryResult(status=DNSStatus.NOT_FOUND, data=[]),
            DNSQueryResult(status=DNSStatus.NOT_FOUND, data=[]),
            DNSQueryResult(status=DNSStatus.FOUND, data=["2001:db8::3"]),
            DNSQueryResult(status=DNSStatus.NOT_FOUND, data=[]),
        ]

        analyzer = IPv6DNSReadinessAnalyzer(resolver=resolver)
        domains = ["alpha.example.com", "beta.example.com", "gamma.example.com"]

        # Act
        structured, raw = process_domains_in_parallel(
            domains,
            analyzer,
            max_workers=3,
            batch_size=2,
            inter_batch_delay=0.0,
        )

        # Assert
        self.assertEqual([item["domain"] for item in structured], domains)
        self.assertEqual([item["domain"] for item in raw], domains)

    def test_parallel_processing_includes_debug_metadata(self) -> None:
        # Arrange
        resolver = MagicMock()
        resolver.resolve.side_effect = [
            DNSQueryResult(
                status=DNSStatus.FOUND,
                data=["2001:db8::1"],
                resolver="8.8.8.8",
                attempts=1,
                resolvers_tried=["8.8.8.8"],
                errors=[],
            ),
            DNSQueryResult(
                status=DNSStatus.NOT_FOUND,
                data=[],
                resolver="1.1.1.1",
                attempts=1,
                resolvers_tried=["1.1.1.1"],
                errors=[],
            ),
        ]

        analyzer = IPv6DNSReadinessAnalyzer(resolver=resolver)

        # Act
        structured, _ = process_domains_in_parallel(
            ["example.com"],
            analyzer,
            max_workers=1,
        )

        # Assert
        self.assertIn("debug", structured[0]["aaaa"])
        self.assertIn("debug", structured[0]["mx"])
        self.assertEqual(structured[0]["aaaa"]["debug"]["final_resolver"], "8.8.8.8")
        self.assertEqual(structured[0]["mx"]["debug"]["final_resolver"], "1.1.1.1")


if __name__ == "__main__":
    unittest.main()
