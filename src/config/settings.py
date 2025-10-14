from dataclasses import dataclass
from typing import List
import os
from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen=True)
class DatabaseConfig:
    host: str = os.getenv('DB_HOST', 'localhost')
    database: str = os.getenv('DB_NAME', 'nirf_ipv6_db')
    user: str = os.getenv('DB_USER', 'postgres')
    password: str = os.getenv('DB_PASSWORD', '')
    port: str = os.getenv('DB_PORT', '5432')

@dataclass(frozen=True)
class ScannerConfig:
    timeout: int = 8
    batch_size: int = 5
    delay_between_scans: int = 2
    version: str = "1.0.0"
    dns_servers: List[str] = None
    
    def __post_init__(self):
        if self.dns_servers is None:
            object.__setattr__(self, 'dns_servers', [
                '8.8.8.8',
                '8.8.4.4', 
                '1.1.1.1',
                '1.0.0.1'
            ])

@dataclass(frozen=True)
class ScoringConfig:
    aaaa_record_points: int = 30
    website_ipv6_points: int = 40
    mail_ipv6_points: int = 20
    performance_bonus_points: int = 10
    
    performance_good_threshold: float = 1.2
    performance_acceptable_threshold: float = 1.5

APP_CONFIG = ScannerConfig()
DB_CONFIG = DatabaseConfig()
SCORING_CONFIG = ScoringConfig()
