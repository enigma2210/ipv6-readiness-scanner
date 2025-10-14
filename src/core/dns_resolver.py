import dns.resolver
import dns.exception
import socket
from typing import Tuple, Optional, List
from ..config.settings import APP_CONFIG
from ..utils.logger import get_logger

logger = get_logger(__name__)

class DNSResolver:
    def __init__(self):
        self._configure_resolver()
    
    def _configure_resolver(self) -> None:
        try:
            self.resolver = dns.resolver.Resolver(configure=False)
            self.resolver.nameservers = APP_CONFIG.dns_servers
            self.resolver.lifetime = APP_CONFIG.timeout
            self.resolver.timeout = 3
            logger.info("DNS resolver configured successfully")
        except Exception as e:
            logger.warning(f"DNS configuration warning: {e}")
            self.resolver = dns.resolver.default_resolver
    
    def check_aaaa_record(self, domain: str) -> Tuple[bool, Optional[str]]:
        try:
            return self._check_via_dns(domain) or self._check_via_socket(domain)
        except Exception as e:
            logger.error(f"AAAA check failed for {domain}: {e}")
            return False, None
    
    def _check_via_dns(self, domain: str) -> Tuple[bool, Optional[str]]:
        try:
            answers = self.resolver.resolve(domain, 'AAAA')
            ipv6_addresses = [str(answer) for answer in answers]
            if ipv6_addresses:
                logger.debug(f"Found AAAA via DNS for {domain}: {ipv6_addresses[0]}")
                return True, ipv6_addresses[0]
        except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN):
            logger.debug(f"No AAAA record found for {domain}")
        except Exception as e:
            logger.debug(f"DNS resolver error for {domain}: {e}")
        return False, None
    
    def _check_via_socket(self, domain: str) -> Tuple[bool, Optional[str]]:
        try:
            result = socket.getaddrinfo(domain, None, socket.AF_INET6)
            if result:
                ipv6_addr = result[0][4][0]
                logger.debug(f"Found AAAA via socket for {domain}: {ipv6_addr}")
                return True, ipv6_addr
        except Exception as e:
            logger.debug(f"Socket AAAA check failed for {domain}: {e}")
        return False, None
    
    def get_mx_records(self, domain: str) -> List[str]:
        try:
            mx_records = self.resolver.resolve(domain, 'MX')
            return [str(mx.exchange).rstrip('.') for mx in mx_records]
        except Exception as e:
            logger.debug(f"MX lookup failed for {domain}: {e}")
            return []
