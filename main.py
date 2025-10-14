#!/usr/bin/env python3

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from src.database.connection import DatabaseConnection, DatabaseHealthCheck
from src.database.operations import UniversityRepository
from src.services.scanner_service import IPv6ScannerService
from src.services.report_service import ReportService
from src.utils.logger import get_logger, ProgressLogger

logger = get_logger(__name__)

def validate_environment():
    logger.info("Validating environment...")
    
    db_connection = DatabaseConnection()
    health_checker = DatabaseHealthCheck(db_connection)
    
    if not health_checker.verify_schema():
        logger.error("Database schema validation failed")
        return False
    
    stats = health_checker.get_database_stats()
    if stats.get('universities_with_domains', 0) == 0:
        logger.error("No universities with domains found in database")
        return False
    
    logger.info(f"Environment validation successful: {stats}")
    return True

def get_scan_options():
    options = {
        "1": (None, "all institutions"),
        "2": (5, "top 5 institutions"),
        "3": (10, "top 10 institutions"),
        "4": (25, "top 25 institutions")
    }
    
    print("\n🎯 Scan Options:")
    for key, (limit, description) in options.items():
        print(f"{key}. Scan {description}")
    
    while True:
        choice = input("\nEnter your choice (1-4): ").strip()
        if choice in options:
            return options[choice][0]
        print("❌ Invalid choice. Please select 1-4.")

def main():
    print("🚀 NIRF IPv6 Readiness Scanner (Clean Architecture)")
    print("=" * 60)
    
    try:
        if not validate_environment():
            logger.error("Environment validation failed. Exiting.")
            return 1
        
        limit = get_scan_options()
        
        db_connection = DatabaseConnection()
        university_repo = UniversityRepository(db_connection)
        scanner_service = IPv6ScannerService(university_repo)
        report_service = ReportService(university_repo)
        
        universities = university_repo.get_universities_for_scanning(limit)
        logger.info(f"Starting scan of {len(universities)} universities")
        
        progress = ProgressLogger(len(universities), logger, "IPv6 Scanning")
        
        results = scanner_service.scan_universities(limit)
        
        progress.complete()
        
        # Generate comprehensive reports
        print("\n📊 Generating comprehensive reports...")
        report_name = report_service.generate_comprehensive_report()
        
        completed_count = sum(1 for r in results if r.scan_status.value == 'completed')
        failed_count = len(results) - completed_count
        
        print(f"\n🎉 Scan Results Summary:")
        print(f"✅ Successfully scanned: {completed_count} universities")
        print(f"❌ Failed scans: {failed_count} universities")
        print(f"📊 Detailed reports generated:")
        if report_name:
            print(f"   📄 CSV Report: reports/{report_name}.csv")
            print(f"   📄 JSON Report: reports/{report_name}.json")
            print(f"   📄 Summary Report: reports/{report_name}_SUMMARY.txt")
        print(f"📝 Detailed logs: logs/ directory")
        
        return 0
        
    except KeyboardInterrupt:
        logger.info("Scan interrupted by user")
        print("\n⏹️  Scan interrupted by user")
        return 1
    except Exception as e:
        logger.error(f"Scan failed with unexpected error: {e}")
        print(f"\n❌ Scan failed: {e}")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
