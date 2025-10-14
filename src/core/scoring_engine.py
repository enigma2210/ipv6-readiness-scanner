from typing import Dict, Any
from ..models.university import IPv6Assessment, ReadinessLevel
from ..config.settings import SCORING_CONFIG
from ..utils.logger import get_logger

logger = get_logger(__name__)

class ScoringEngine:
    def calculate_score(self, assessment: IPv6Assessment) -> int:
        score = 0
        
        score += self._score_aaaa_record(assessment.dns_aaaa_exists)
        score += self._score_website_ipv6(assessment.website_ipv6_accessible)
        score += self._score_mail_ipv6(assessment.mail_ipv6_support)
        score += self._score_performance(assessment.ipv4_response_time, assessment.ipv6_response_time)
        
        return min(score, 100)
    
    def _score_aaaa_record(self, has_aaaa: bool) -> int:
        return SCORING_CONFIG.aaaa_record_points if has_aaaa else 0
    
    def _score_website_ipv6(self, has_ipv6_web: bool) -> int:
        return SCORING_CONFIG.website_ipv6_points if has_ipv6_web else 0
    
    def _score_mail_ipv6(self, has_ipv6_mail: bool) -> int:
        return SCORING_CONFIG.mail_ipv6_points if has_ipv6_mail else 0
    
    def _score_performance(self, ipv4_time: int, ipv6_time: int) -> int:
        if not (ipv4_time and ipv6_time and ipv4_time > 0):
            return 0
        
        ratio = ipv6_time / ipv4_time
        
        if ratio <= SCORING_CONFIG.performance_good_threshold:
            return SCORING_CONFIG.performance_bonus_points
        elif ratio <= SCORING_CONFIG.performance_acceptable_threshold:
            return SCORING_CONFIG.performance_bonus_points // 2
        
        return 0
    
    def determine_readiness_level(self, score: int) -> ReadinessLevel:
        if score >= 80:
            return ReadinessLevel.ADVANCED
        elif score >= 60:
            return ReadinessLevel.READY
        elif score >= 30:
            return ReadinessLevel.PARTIAL
        else:
            return ReadinessLevel.NOT_READY
