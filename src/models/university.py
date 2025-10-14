from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from enum import Enum

class ReadinessLevel(Enum):
    ADVANCED = "Advanced"
    READY = "Ready"
    PARTIAL = "Partial"
    NOT_READY = "Not Ready"

class ScanStatus(Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"

@dataclass
class University:
    id: int
    institution_name: str
    website_domain: str
    nirf_rank: int
    institution_type: str

@dataclass
class IPv6Assessment:
    university_id: int
    dns_aaaa_exists: bool = False
    ipv6_address: Optional[str] = None
    website_ipv6_accessible: bool = False
    mail_ipv6_support: bool = False
    ipv4_response_time: Optional[int] = None
    ipv6_response_time: Optional[int] = None
    ipv6_score: int = 0
    readiness_level: ReadinessLevel = ReadinessLevel.NOT_READY
    scan_status: ScanStatus = ScanStatus.PENDING
    scan_timestamp: Optional[datetime] = None
    error_message: Optional[str] = None
