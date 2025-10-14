from typing import List, Optional
import time
from datetime import datetime

from ..models.university import University, IPv6Assessment, ScanStatus
from ..core.dns_resolver import DNSResolver
from ..core.connectivity_tester import ConnectivityTester
from ..core.scoring_engine import ScoringEngine
from ..database.operations import UniversityRepository
from ..config.settings import APP_CONFIG
from ..utils.logger import get_logger

logger = get_logger(__name__)

class IPv6ScannerService:
    def __init__(self, university_repo: UniversityRepository):
        self.university_repo = university_repo
        self.dns_resolver = DNSResolver()
        self.connectivity_tester = ConnectivityTester()
        self.scoring_engine = ScoringEngine()
    
    def scan_universities(self, limit: Optional[int] = None) -> List[IPv6Assessment]:
        universities = self.university_repo.get_universities_for_scanning(limit)
        logger.info(f"Starting scan of {len(universities)} universities")
        
        results = []
        for i, university in enumerate(universities, 1):
            logger.info(f"Scanning {i}/{len(universities)}: {university.institution_name}")
            
            assessment = self._scan_single_university(university)
            self.university_repo.update_assessment(assessment)
            results.append(assessment)
            
            if i < len(universities):
                time.sleep(APP_CONFIG.delay_between_scans)
        
        return results
    
    def _scan_single_university(self, university: University) -> IPv6Assessment:
        assessment = IPv6Assessment(
            university_id=university.id,
            scan_timestamp=datetime.now()
        )
        
        try:
            assessment = self._perform_ipv4_test(university, assessment)
            assessment = self._perform_ipv6_test(university, assessment)
            assessment = self._perform_mail_test(university, assessment)
            
            assessment.ipv6_score = self.scoring_engine.calculate_score(assessment)
            assessment.readiness_level = self.scoring_engine.determine_readiness_level(assessment.ipv6_score)
            assessment.scan_status = ScanStatus.COMPLETED
            
        except Exception as e:
            logger.error(f"Scan failed for {university.institution_name}: {e}")
            assessment.scan_status = ScanStatus.FAILED
            assessment.error_message = str(e)
        
        return assessment
    
    def _perform_ipv4_test(self, university: University, assessment: IPv6Assessment) -> IPv6Assessment:
        success, response_time = self.connectivity_tester.test_website_connectivity(university.website_domain)
        assessment.ipv4_response_time = int(response_time) if response_time else None
        return assessment
    
    def _perform_ipv6_test(self, university: University, assessment: IPv6Assessment) -> IPv6Assessment:
        has_aaaa, ipv6_address = self.dns_resolver.check_aaaa_record(university.website_domain)
        assessment.dns_aaaa_exists = has_aaaa
        assessment.ipv6_address = ipv6_address
        
        if has_aaaa:
            success, response_time = self.connectivity_tester.test_website_connectivity(university.website_domain)
            assessment.website_ipv6_accessible = success
            assessment.ipv6_response_time = int(response_time) if response_time else None
        
        return assessment
    
    def _perform_mail_test(self, university: University, assessment: IPv6Assessment) -> IPv6Assessment:
        mx_records = self.dns_resolver.get_mx_records(university.website_domain)
        
        for mx_domain in mx_records:
            has_aaaa, _ = self.dns_resolver.check_aaaa_record(mx_domain)
            if has_aaaa:
                assessment.mail_ipv6_support = True
                break
        
        return assessment
