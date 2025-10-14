import psycopg2
from psycopg2.extras import RealDictCursor
from contextlib import contextmanager
from typing import Generator
from ..config.settings import DB_CONFIG
from ..utils.logger import get_logger

logger = get_logger(__name__)

class DatabaseConnection:
    def __init__(self):
        self._connection = None
        self._test_connection()
    
    def _test_connection(self) -> None:
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT 1")
            logger.info("Database connection test successful")
        except Exception as e:
            logger.error(f"Database connection test failed: {e}")
            raise ConnectionError(f"Unable to connect to database: {e}")
    
    @contextmanager
    def get_connection(self) -> Generator[psycopg2.extensions.connection, None, None]:
        connection = None
        try:
            connection = psycopg2.connect(
                host=DB_CONFIG.host,
                database=DB_CONFIG.database,
                user=DB_CONFIG.user,
                password=DB_CONFIG.password,
                port=DB_CONFIG.port
            )
            connection.autocommit = True
            yield connection
        except Exception as e:
            if connection:
                connection.rollback()
            logger.error(f"Database connection error: {e}")
            raise
        finally:
            if connection:
                connection.close()
    
    @contextmanager
    def get_cursor(self, cursor_factory=RealDictCursor) -> Generator[psycopg2.extensions.cursor, None, None]:
        with self.get_connection() as connection:
            cursor = None
            try:
                cursor = connection.cursor(cursor_factory=cursor_factory)
                yield cursor
            except Exception as e:
                connection.rollback()
                logger.error(f"Database cursor error: {e}")
                raise
            finally:
                if cursor:
                    cursor.close()

class DatabaseHealthCheck:
    def __init__(self, db_connection: DatabaseConnection):
        self.db = db_connection
    
    def verify_schema(self) -> bool:
        required_tables = ['university_ipv6_assessment']
        required_columns = [
            'id', 'institution_name', 'website_domain', 'nirf_rank',
            'website_ipv6_enabled', 'dns_aaaa_record_exists', 'ipv6_address',
            'mail_server_ipv6', 'ipv6_readiness_score', 'readiness_level',
            'scan_status', 'last_scanned'
        ]
        
        try:
            with self.db.get_cursor() as cursor:
                for table in required_tables:
                    cursor.execute("""
                        SELECT column_name 
                        FROM information_schema.columns 
                        WHERE table_name = %s
                    """, (table,))
                    
                    existing_columns = [row['column_name'] for row in cursor.fetchall()]
                    missing_columns = set(required_columns) - set(existing_columns)
                    
                    if missing_columns:
                        logger.error(f"Missing columns in {table}: {missing_columns}")
                        return False
                
                logger.info("Database schema verification successful")
                return True
                
        except Exception as e:
            logger.error(f"Database schema verification failed: {e}")
            return False
    
    def get_database_stats(self) -> dict:
        try:
            with self.db.get_cursor() as cursor:
                cursor.execute("""
                    SELECT 
                        COUNT(*) as total_universities,
                        COUNT(CASE WHEN scan_status = 'completed' THEN 1 END) as completed_scans,
                        COUNT(CASE WHEN website_domain IS NOT NULL THEN 1 END) as universities_with_domains
                    FROM university_ipv6_assessment
                """)
                
                stats = cursor.fetchone()
                logger.info(f"Database stats: {stats}")
                return dict(stats)
                
        except Exception as e:
            logger.error(f"Failed to get database stats: {e}")
            return {}
