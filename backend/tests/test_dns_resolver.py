import unittest
from unittest.mock import MagicMock, patch

import dns.exception
import dns.resolver

from dns_resolver import DNSResolver, DNSStatus


class TestDNSResolver(unittest.TestCase):
    @patch("dns_resolver.dns.resolver.Resolver")
    def test_resolve_returns_found_for_successful_lookup(self, resolver_cls) -> None:
        # Arrange
        resolver_instance = MagicMock()
        resolver_cls.return_value = resolver_instance

        mock_answer = [MagicMock(address="2001:db8::1")]
        resolver_instance.resolve.return_value = mock_answer

        resolver = DNSResolver(resolvers=["8.8.8.8"])

        # Act
        result = resolver.resolve("example.com", "AAAA")

        # Assert
        self.assertEqual(result.status, DNSStatus.FOUND)
        self.assertEqual(result.data, ["2001:db8::1"])

    @patch("dns_resolver.dns.resolver.Resolver")
    def test_resolve_maps_no_answer_to_not_found(self, resolver_cls) -> None:
        # Arrange
        resolver_instance = MagicMock()
        resolver_cls.return_value = resolver_instance
        resolver_instance.resolve.side_effect = dns.resolver.NoAnswer()

        resolver = DNSResolver(resolvers=["8.8.8.8"])

        # Act
        result = resolver.resolve("example.com", "AAAA")

        # Assert
        self.assertEqual(result.status, DNSStatus.NOT_FOUND)
        self.assertEqual(result.data, [])

    @patch("dns_resolver.dns.resolver.Resolver")
    def test_resolve_maps_explicit_nxdomain_correctly(self, resolver_cls) -> None:
        # Arrange
        resolver_instance = MagicMock()
        resolver_cls.return_value = resolver_instance
        resolver_instance.resolve.side_effect = dns.resolver.NXDOMAIN()

        resolver = DNSResolver(resolvers=["8.8.8.8"])

        # Act
        result = resolver.resolve("no-such-domain.invalid", "AAAA")

        # Assert
        self.assertEqual(result.status, DNSStatus.NXDOMAIN)
        self.assertEqual(result.resolvers_tried, ["8.8.8.8"])
        self.assertEqual(result.resolver, "8.8.8.8")

    @patch("dns_resolver.dns.resolver.Resolver")
    def test_resolve_retries_after_timeout_and_succeeds(self, resolver_cls) -> None:
        # Arrange
        first = MagicMock()
        second = MagicMock()

        first.resolve.side_effect = dns.resolver.Timeout()
        second.resolve.return_value = [MagicMock(address="2001:db8::10")]

        resolver_cls.side_effect = [first, second]

        resolver = DNSResolver(resolvers=["8.8.8.8", "1.1.1.1"])

        # Act
        result = resolver.resolve("example.com", "AAAA")

        # Assert
        self.assertEqual(result.status, DNSStatus.FOUND)
        self.assertEqual(result.attempts, 2)
        self.assertEqual(len(result.errors), 1)
        self.assertEqual(result.resolvers_tried, ["8.8.8.8", "1.1.1.1"])
        self.assertEqual(result.resolver, "1.1.1.1")

    @patch("dns_resolver.dns.resolver.Resolver")
    def test_resolve_returns_error_when_all_resolvers_fail(self, resolver_cls) -> None:
        # Arrange
        first = MagicMock()
        second = MagicMock()
        first.resolve.side_effect = dns.resolver.Timeout()
        second.resolve.side_effect = dns.exception.DNSException("resolver failed")

        resolver_cls.side_effect = [first, second]

        resolver = DNSResolver(resolvers=["8.8.8.8", "1.1.1.1"])

        # Act
        result = resolver.resolve("example.com", "MX")

        # Assert
        self.assertEqual(result.status, DNSStatus.ERROR)
        self.assertEqual(result.attempts, 2)
        self.assertEqual(len(result.errors), 2)

    @patch("dns_resolver.dns.resolver.Resolver")
    def test_resolve_mixed_failures_then_no_answer(self, resolver_cls) -> None:
        # Arrange
        first = MagicMock()
        second = MagicMock()
        third = MagicMock()

        first.resolve.side_effect = dns.resolver.Timeout()
        second.resolve.side_effect = dns.resolver.NoNameservers()
        third.resolve.side_effect = dns.resolver.NoAnswer()

        resolver_cls.side_effect = [first, second, third]

        resolver = DNSResolver(resolvers=["8.8.8.8", "1.1.1.1", "9.9.9.9"])

        # Act
        result = resolver.resolve("example.com", "MX")

        # Assert
        self.assertEqual(result.status, DNSStatus.NOT_FOUND)
        self.assertEqual(result.attempts, 3)
        self.assertEqual(result.resolvers_tried, ["8.8.8.8", "1.1.1.1", "9.9.9.9"])
        self.assertEqual(result.resolver, "9.9.9.9")
        self.assertEqual(len(result.errors), 2)

    @patch("dns_resolver.dns.resolver.Resolver")
    def test_resolve_timeout_only_never_maps_to_nxdomain(self, resolver_cls) -> None:
        # Arrange
        first = MagicMock()
        second = MagicMock()
        first.resolve.side_effect = dns.resolver.Timeout()
        second.resolve.side_effect = dns.resolver.Timeout()
        resolver_cls.side_effect = [first, second]

        resolver = DNSResolver(resolvers=["8.8.8.8", "1.1.1.1"])

        # Act
        result = resolver.resolve("example.com", "AAAA")

        # Assert
        self.assertEqual(result.status, DNSStatus.ERROR)
        self.assertNotEqual(result.status, DNSStatus.NXDOMAIN)

    @patch("dns_resolver.dns.resolver.Resolver")
    def test_to_structured_contains_debug_metadata(self, resolver_cls) -> None:
        # Arrange
        resolver_instance = MagicMock()
        resolver_cls.return_value = resolver_instance
        resolver_instance.resolve.return_value = [MagicMock(address="2001:db8::1")]

        resolver = DNSResolver(resolvers=["8.8.8.8"])

        # Act
        result = resolver.resolve("example.com", "AAAA")
        structured = result.to_structured()

        # Assert
        self.assertIn("debug", structured)
        self.assertEqual(structured["debug"]["resolvers_tried"], ["8.8.8.8"])
        self.assertEqual(structured["debug"]["final_resolver"], "8.8.8.8")
        self.assertEqual(structured["debug"]["attempt_count"], 1)


if __name__ == "__main__":
    unittest.main()
