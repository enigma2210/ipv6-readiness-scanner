import requests
import time
from typing import Tuple, Optional
from ..config.settings import APP_CONFIG
from ..utils.logger import get_logger
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

logger = get_logger(__name__)

class ConnectivityTester:
    def __init__(self):
        self.timeout = APP_CONFIG.timeout
        self.session = self._create_session()
    
    def _create_session(self) -> requests.Session:
        session = requests.Session()
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) IPv6-Scanner/1.0'
        })
        return session
    
    def test_website_connectivity(self, domain: str) -> Tuple[bool, Optional[float]]:
        protocols = ['https', 'http']
        
        for protocol in protocols:
            success, response_time = self._test_protocol(domain, protocol)
            if success:
                return True, response_time
        
        logger.debug(f"All connection attempts failed for {domain}")
        return False, None
    
    def _test_protocol(self, domain: str, protocol: str) -> Tuple[bool, Optional[float]]:
        try:
            url = f"{protocol}://{domain}"
            start_time = time.time()
            
            response = self.session.get(
                url,
                timeout=self.timeout,
                verify=False,
                allow_redirects=True
            )
            
            response_time = (time.time() - start_time) * 1000
            success_codes = [200, 301, 302, 303, 307, 308, 403, 404]
            
            if response.status_code in success_codes:
                logger.debug(f"{protocol.upper()} connection successful for {domain}")
                return True, response_time
            
            logger.debug(f"{protocol.upper()} returned {response.status_code} for {domain}")
            return False, None
            
        except requests.exceptions.Timeout:
            logger.debug(f"{protocol.upper()} timeout for {domain}")
        except requests.exceptions.ConnectionError:
            logger.debug(f"{protocol.upper()} connection error for {domain}")
        except Exception as e:
            logger.debug(f"{protocol.upper()} error for {domain}: {e}")
        
        return False, None
