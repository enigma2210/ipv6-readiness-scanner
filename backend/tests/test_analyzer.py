import unittest
from unittest.mock import MagicMock

from analyzer import IPv6DNSReadinessAnalyzer
from dns_resolver import DNSQueryResult, DNSStatus


class TestAnalyzer(unittest.TestCase):
    def test_invalid_domain_returns_domain_invalid_interpretation(self) -> None:
        # Arrange
        analyzer = IPv6DNSReadinessAnalyzer(resolver=MagicMock())

        # Act
        structured, raw = analyzer.analyze_domain("invalid_domain")

        # Assert
        self.assertEqual(structured["interpretation"], "Domain Invalid")
        self.assertEqual(structured["aaaa"]["status"], DNSStatus.ERROR)
        self.assertEqual(raw["mx"]["status"], DNSStatus.ERROR)

    def test_interpretation_ipv6_ready_and_mail_configured(self) -> None:
        # Arrange
        resolver = MagicMock()
        resolver.resolve.side_effect = [
            DNSQueryResult(status=DNSStatus.FOUND, data=["2001:db8::1"]),
            DNSQueryResult(status=DNSStatus.FOUND, data=["10 mx.example.com"]),
        ]

        analyzer = IPv6DNSReadinessAnalyzer(resolver=resolver)

        # Act
        structured, _ = analyzer.analyze_domain("example.com")

        # Assert
        self.assertEqual(structured["interpretation"], "IPv6 Ready + Mail Configured")

    def test_interpretation_only_mx_present(self) -> None:
        # Arrange
        resolver = MagicMock()
        resolver.resolve.side_effect = [
            DNSQueryResult(status=DNSStatus.NOT_FOUND, data=[]),
            DNSQueryResult(status=DNSStatus.FOUND, data=["10 mx.example.com"]),
        ]

        analyzer = IPv6DNSReadinessAnalyzer(resolver=resolver)

        # Act
        structured, _ = analyzer.analyze_domain("example.com")

        # Assert
        self.assertEqual(structured["interpretation"], "No IPv6, Mail Present (Upgrade Needed)")

    def test_interpretation_only_aaaa_present(self) -> None:
        # Arrange
        resolver = MagicMock()
        resolver.resolve.side_effect = [
            DNSQueryResult(status=DNSStatus.FOUND, data=["2001:db8::1"]),
            DNSQueryResult(status=DNSStatus.NOT_FOUND, data=[]),
        ]

        analyzer = IPv6DNSReadinessAnalyzer(resolver=resolver)

        # Act
        structured, _ = analyzer.analyze_domain("example.com")

        # Assert
        self.assertEqual(structured["interpretation"], "IPv6 Ready, No Mail Server")

    def test_nxdomain_short_circuits_mx_resolution(self) -> None:
        # Arrange
        resolver = MagicMock()
        resolver.resolve.side_effect = [DNSQueryResult(status=DNSStatus.NXDOMAIN, data=[])]

        analyzer = IPv6DNSReadinessAnalyzer(resolver=resolver)

        # Act
        structured, _ = analyzer.analyze_domain("missing-domain.example")

        # Assert
        self.assertEqual(structured["aaaa"]["status"], DNSStatus.NXDOMAIN)
        self.assertEqual(structured["mx"]["status"], DNSStatus.NXDOMAIN)
        self.assertEqual(structured["interpretation"], "Domain Invalid")


if __name__ == "__main__":
    unittest.main()
