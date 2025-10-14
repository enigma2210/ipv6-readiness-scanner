import json
import csv
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any
import pandas as pd

from ..database.operations import UniversityRepository
from ..models.university import ReadinessLevel
from ..config.settings import APP_CONFIG
from ..utils.logger import get_logger

logger = get_logger(__name__)

class ReportService:
    def __init__(self, university_repo: UniversityRepository):
        self.university_repo = university_repo
        self.reports_dir = Path("reports")
        self.reports_dir.mkdir(exist_ok=True)
        
    def generate_comprehensive_report(self) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_name = f"ipv6_readiness_report_{timestamp}"
        
        logger.info("Generating comprehensive IPv6 readiness report")
        
        data = self._fetch_scan_data()
        if not data:
            logger.warning("No scan data available for report generation")
            return ""
        
        self._generate_csv_report(data, report_name)
        self._generate_json_report(data, report_name)
        self._generate_summary_report(data, report_name)
        
        logger.info(f"Reports generated successfully in reports/ directory")
        return report_name
    
    def _fetch_scan_data(self) -> List[Dict[str, Any]]:
        return self.university_repo.get_all_scan_results()
    
    def _generate_csv_report(self, data: List[Dict[str, Any]], report_name: str) -> None:
        csv_file = self.reports_dir / f"{report_name}.csv"
        
        if not data:
            return
        
        fieldnames = data[0].keys()
        
        with open(csv_file, 'w', newline='', encoding='utf-8') as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)
        
        logger.info(f"CSV report saved: {csv_file}")
    
    def _generate_json_report(self, data: List[Dict[str, Any]], report_name: str) -> None:
        json_file = self.reports_dir / f"{report_name}.json"
        
        report_data = {
            "metadata": {
                "generated_at": datetime.now().isoformat(),
                "scanner_version": "1.0.0",
                "total_institutions": len(data),
                "scan_summary": self._calculate_summary_stats(data)
            },
            "institutions": data
        }
        
        with open(json_file, 'w', encoding='utf-8') as file:
            json.dump(report_data, file, indent=2, default=str)
        
        logger.info(f"JSON report saved: {json_file}")
    
    def _generate_summary_report(self, data: List[Dict[str, Any]], report_name: str) -> None:
        summary_file = self.reports_dir / f"{report_name}_SUMMARY.txt"
        
        stats = self._calculate_detailed_stats(data)
        
        with open(summary_file, 'w', encoding='utf-8') as file:
            file.write("=" * 80 + "\n")
            file.write("🎯 NIRF IPv6 READINESS ASSESSMENT REPORT\n")
            file.write("=" * 80 + "\n")
            file.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            file.write(f"Total Institutions Analyzed: {len(data)}\n\n")
            
            
            file.write("📊 OVERALL STATISTICS\n")
            file.write("-" * 40 + "\n")
            file.write(f"Average IPv6 Score: {stats['avg_score']:.1f}/100\n")
            file.write(f"Highest Score: {stats['max_score']}/100\n")
            file.write(f"Lowest Score: {stats['min_score']}/100\n")
            file.write(f"Standard Deviation: {stats['score_stddev']:.1f}\n\n")
            
            
            file.write("📈 IPv6 ADOPTION RATES\n")
            file.write("-" * 40 + "\n")
            file.write(f"DNS AAAA Records: {stats['aaaa_count']}/{len(data)} ({stats['aaaa_percentage']:.1f}%)\n")
            file.write(f"IPv6 Websites: {stats['web_ipv6_count']}/{len(data)} ({stats['web_ipv6_percentage']:.1f}%)\n")
            file.write(f"IPv6 Mail Servers: {stats['mail_ipv6_count']}/{len(data)} ({stats['mail_ipv6_percentage']:.1f}%)\n\n")
            
            
            file.write("🏆 READINESS LEVEL DISTRIBUTION\n")
            file.write("-" * 40 + "\n")
            for level, count in stats['readiness_distribution'].items():
                percentage = (count / len(data)) * 100 if data else 0
                file.write(f"{level}: {count} institutions ({percentage:.1f}%)\n")
            file.write("\n")
            
            
            file.write("🥇 TOP 10 IPv6-READY INSTITUTIONS\n")
            file.write("-" * 80 + "\n")
            file.write(f"{'Rank':<5} {'NIRF':<5} {'Institution':<40} {'Score':<6} {'Level':<10}\n")
            file.write("-" * 80 + "\n")
            
            top_performers = sorted(data, key=lambda x: (-x.get('ipv6_readiness_score', 0), x.get('nirf_rank', 999)))[:10]
            for i, inst in enumerate(top_performers, 1):
                file.write(f"{i:<5} {inst.get('nirf_rank', 'N/A'):<5} {str(inst.get('institution_name', ''))[:37]:<40} {inst.get('ipv6_readiness_score', 0):<6} {inst.get('readiness_level', ''):<10}\n")
            
            file.write("\n")
            
            
            file.write("🏛️  INSTITUTION TYPE ANALYSIS\n")
            file.write("-" * 50 + "\n")
            file.write(f"{'Type':<12} {'Count':<8} {'Avg Score':<12} {'IPv6 Web %':<12}\n")
            file.write("-" * 50 + "\n")
            
            for inst_type, type_stats in stats['type_analysis'].items():
                file.write(f"{inst_type:<12} {type_stats['count']:<8} {type_stats['avg_score']:<12.1f} {type_stats['web_ipv6_percentage']:<12.1f}\n")
            
            file.write("\n")
            
            
            file.write("💡 KEY INSIGHTS\n")
            file.write("-" * 40 + "\n")
            file.write("✅ IPv6 LEADERS:\n")
            
            leaders = [inst for inst in top_performers[:3] if inst.get('ipv6_readiness_score', 0) > 70]
            for leader in leaders:
                file.write(f"   • {leader.get('institution_name', '')} (Score: {leader.get('ipv6_readiness_score', 0)})\n")
            
            file.write("\n⚠️  CRITICAL GAPS:\n")
            web_ready_pct = stats['web_ipv6_percentage']
            if web_ready_pct < 20:
                file.write(f"   • Only {web_ready_pct:.1f}% of institutions have IPv6-enabled websites\n")
            
            mail_ready_pct = stats['mail_ipv6_percentage']
            file.write(f"   • {mail_ready_pct:.1f}% have IPv6-enabled mail servers\n")
            
            avg_score = stats['avg_score']
            if avg_score < 40:
                file.write(f"   • Overall average score ({avg_score:.1f}/100) indicates significant infrastructure gaps\n")
            
            file.write("\n🚀 RECOMMENDATIONS:\n")
            file.write("   1. Prioritize IPv6 website deployment across all institutions\n")
            file.write("   2. Study and replicate best practices from top performers\n")
            file.write("   3. Implement systematic IPv6 transition planning\n")
            file.write("   4. Establish IPv6 readiness benchmarks and monitoring\n")
        
        logger.info(f"Summary report saved: {summary_file}")
    
    def _calculate_summary_stats(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not data:
            return {}
        
        scores = [inst.get('ipv6_readiness_score', 0) for inst in data]
        
        return {
            "total_scanned": len(data),
            "avg_score": sum(scores) / len(scores),
            "max_score": max(scores),
            "min_score": min(scores),
            "ipv6_websites": sum(1 for inst in data if inst.get('website_ipv6_enabled')),
            "ipv6_mail": sum(1 for inst in data if inst.get('mail_server_ipv6')),
            "aaaa_records": sum(1 for inst in data if inst.get('dns_aaaa_record_exists'))
        }
    
    def _calculate_detailed_stats(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not data:
            return {}
        
        scores = [inst.get('ipv6_readiness_score', 0) for inst in data]
        avg_score = sum(scores) / len(scores)
        variance = sum((score - avg_score) ** 2 for score in scores) / len(scores)
        stddev = variance ** 0.5
        
        aaaa_count = sum(1 for inst in data if inst.get('dns_aaaa_record_exists'))
        web_ipv6_count = sum(1 for inst in data if inst.get('website_ipv6_enabled'))
        mail_ipv6_count = sum(1 for inst in data if inst.get('mail_server_ipv6'))
        
        readiness_distribution = {}
        for level in ReadinessLevel:
            readiness_distribution[level.value] = sum(1 for inst in data if inst.get('readiness_level') == level.value)
        
        # Institution type analysis
        type_analysis = {}
        type_groups = {}
        
        for inst in data:
            inst_type = inst.get('institution_type', 'Unknown')
            if inst_type not in type_groups:
                type_groups[inst_type] = []
            type_groups[inst_type].append(inst)
        
        for inst_type, institutions in type_groups.items():
            type_scores = [inst.get('ipv6_readiness_score', 0) for inst in institutions]
            web_ipv6_in_type = sum(1 for inst in institutions if inst.get('website_ipv6_enabled'))
            
            type_analysis[inst_type] = {
                'count': len(institutions),
                'avg_score': sum(type_scores) / len(type_scores) if type_scores else 0,
                'web_ipv6_percentage': (web_ipv6_in_type / len(institutions)) * 100 if institutions else 0
            }
        
        return {
            'avg_score': avg_score,
            'max_score': max(scores) if scores else 0,
            'min_score': min(scores) if scores else 0,
            'score_stddev': stddev,
            'aaaa_count': aaaa_count,
            'aaaa_percentage': (aaaa_count / len(data)) * 100,
            'web_ipv6_count': web_ipv6_count,
            'web_ipv6_percentage': (web_ipv6_count / len(data)) * 100,
            'mail_ipv6_count': mail_ipv6_count,
            'mail_ipv6_percentage': (mail_ipv6_count / len(data)) * 100,
            'readiness_distribution': readiness_distribution,
            'type_analysis': type_analysis
        }
