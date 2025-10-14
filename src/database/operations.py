from typing import List, Optional
import psycopg2
from psycopg2.extras import RealDictCursor
from ..models.university import University, IPv6Assessment
from .connection import DatabaseConnection
from ..utils.logger import get_logger

logger = get_logger(__name__)

class UniversityRepository:
    def __init__(self, db_connection: DatabaseConnection):
        self.db = db_connection
    
    def get_universities_for_scanning(self, limit: Optional[int] = None) -> List[University]:
        query = """
            SELECT id, institution_name, website_domain, nirf_rank, institution_type
            FROM university_ipv6_assessment 
            WHERE website_domain IS NOT NULL 
            ORDER BY nirf_rank
        """
        
        if limit:
            query += f" LIMIT {limit}"
        
        with self.db.get_cursor() as cursor:
            cursor.execute(query)
            results = cursor.fetchall()
            
        return [University(**row) for row in results]
    
    def get_all_scan_results(self) -> List[dict]:
        """Get all scan results for reporting"""
        query = """
            SELECT 
                id, institution_name, nirf_rank, institution_type, 
                website_domain, ipv6_readiness_score, readiness_level,
                dns_aaaa_record_exists, website_ipv6_enabled, mail_server_ipv6,
                response_time_ipv4, response_time_ipv6, ipv6_address,
                last_scanned, scan_status
            FROM university_ipv6_assessment 
            WHERE scan_status = 'completed'
            ORDER BY nirf_rank
        """
    
        with self.db.get_cursor() as cursor:
            cursor.execute(query)
            results = cursor.fetchall()
    
        return [dict(row) for row in results]

    def update_assessment(self, assessment: IPv6Assessment) -> bool:
        query = """
            UPDATE university_ipv6_assessment SET
                website_ipv6_enabled = %s,
                dns_aaaa_record_exists = %s,
                ipv6_address = %s,
                mail_server_ipv6 = %s,
                ipv6_readiness_score = %s,
                readiness_level = %s,
                last_scanned = %s,
                scan_status = %s,
                response_time_ipv4 = %s,
                response_time_ipv6 = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
        """
        
        try:
            with self.db.get_cursor() as cursor:
                cursor.execute(query, (
                    assessment.website_ipv6_accessible,
                    assessment.dns_aaaa_exists,
                    assessment.ipv6_address,
                    assessment.mail_ipv6_support,
                    assessment.ipv6_score,
                    assessment.readiness_level.value,
                    assessment.scan_timestamp,
                    assessment.scan_status.value,
                    assessment.ipv4_response_time,
                    assessment.ipv6_response_time,
                    assessment.university_id
                ))
            return True
        except Exception as e:
            logger.error(f"Failed to update assessment for university {assessment.university_id}: {e}")
            return False
