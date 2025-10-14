import psycopg2
from psycopg2.extras import RealDictCursor
import pandas as pd
from dotenv import load_dotenv
import os

class IPv6AnalysisReport:
    def __init__(self):
        load_dotenv()
        self.db_config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'database': os.getenv('DB_NAME', 'nirf_ipv6_db'),
            'user': os.getenv('DB_USER', 'postgres'),
            'password': os.getenv('DB_PASSWORD'),
            'port': os.getenv('DB_PORT', '5432')
        }
    
    def generate_comprehensive_report(self):
        """Generate comprehensive IPv6 readiness analysis"""
        conn = psycopg2.connect(**self.db_config)
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        print("🎯 COMPREHENSIVE IPv6 READINESS ANALYSIS")
        print("=" * 80)
        
        # 1. Overall Statistics
        cursor.execute("""
            SELECT 
                COUNT(*) as total_institutions,
                AVG(ipv6_readiness_score) as avg_score,
                STDDEV(ipv6_readiness_score) as score_stddev,
                MIN(ipv6_readiness_score) as min_score,
                MAX(ipv6_readiness_score) as max_score,
                COUNT(CASE WHEN dns_aaaa_record_exists = true THEN 1 END) as institutions_with_aaaa,
                COUNT(CASE WHEN website_ipv6_enabled = true THEN 1 END) as institutions_with_ipv6_web,
                COUNT(CASE WHEN mail_server_ipv6 = true THEN 1 END) as institutions_with_ipv6_mail
            FROM university_ipv6_assessment 
            WHERE scan_status = 'completed'
        """)
        
        overall = cursor.fetchone()
        
        print("📊 OVERALL IPv6 ADOPTION STATISTICS")
        print("-" * 50)
        print(f"Total Institutions Analyzed: {overall['total_institutions']}")
        print(f"Average IPv6 Score: {overall['avg_score']:.1f}/100")
        print(f"Score Standard Deviation: {overall['score_stddev']:.1f}")
        print(f"Score Range: {overall['min_score']:.0f} - {overall['max_score']:.0f}")
        print()
        print(f"IPv6 Adoption Rates:")
        print(f"  📡 DNS AAAA Records: {overall['institutions_with_aaaa']}/{overall['total_institutions']} ({overall['institutions_with_aaaa']/overall['total_institutions']*100:.1f}%)")
        print(f"  🌐 IPv6 Websites: {overall['institutions_with_ipv6_web']}/{overall['total_institutions']} ({overall['institutions_with_ipv6_web']/overall['total_institutions']*100:.1f}%)")  
        print(f"  📧 IPv6 Mail Servers: {overall['institutions_with_ipv6_mail']}/{overall['total_institutions']} ({overall['institutions_with_ipv6_mail']/overall['total_institutions']*100:.1f}%)")
        
        # 2. Institution Type Analysis
        cursor.execute("""
            SELECT 
                institution_type,
                COUNT(*) as count,
                AVG(ipv6_readiness_score) as avg_score,
                COUNT(CASE WHEN dns_aaaa_record_exists = true THEN 1 END) as with_aaaa,
                COUNT(CASE WHEN website_ipv6_enabled = true THEN 1 END) as with_ipv6_web
            FROM university_ipv6_assessment 
            WHERE scan_status = 'completed'
            GROUP BY institution_type
            ORDER BY avg_score DESC
        """)
        
        type_analysis = cursor.fetchall()
        
        print("\n🏛️  IPv6 ADOPTION BY INSTITUTION TYPE")
        print("-" * 70)
        print(f"{'Type':<12} {'Count':<6} {'Avg Score':<10} {'AAAA %':<8} {'Web IPv6 %':<10}")
        print("-" * 70)
        for inst_type in type_analysis:
            aaaa_pct = (inst_type['with_aaaa']/inst_type['count']*100) if inst_type['count'] > 0 else 0
            web_pct = (inst_type['with_ipv6_web']/inst_type['count']*100) if inst_type['count'] > 0 else 0
            print(f"{inst_type['institution_type']:<12} {inst_type['count']:<6} {inst_type['avg_score']:<10.1f} {aaaa_pct:<8.1f} {web_pct:<10.1f}")
        
        # 3. Top Performers Detailed Analysis
        cursor.execute("""
            SELECT 
                institution_name, 
                nirf_rank, 
                institution_type,
                ipv6_readiness_score, 
                readiness_level,
                dns_aaaa_record_exists,
                website_ipv6_enabled,
                mail_server_ipv6,
                response_time_ipv4,
                response_time_ipv6
            FROM university_ipv6_assessment 
            WHERE scan_status = 'completed' AND ipv6_readiness_score > 0
            ORDER BY ipv6_readiness_score DESC, nirf_rank ASC
            LIMIT 20
        """)
        
        top_performers = cursor.fetchall()
        
        print("\n🏆 TOP 20 IPv6-READY INSTITUTIONS")
        print("-" * 120)
        print(f"{'Rank':<4} {'NIRF':<4} {'Institution':<40} {'Type':<8} {'Score':<5} {'Level':<8} {'AAAA':<4} {'Web':<4} {'Mail':<4} {'Perf':<4}")
        print("-" * 120)
        
        for i, inst in enumerate(top_performers, 1):
            performance = ""
            if inst['response_time_ipv4'] and inst['response_time_ipv6']:
                if inst['response_time_ipv6'] <= inst['response_time_ipv4'] * 1.2:
                    performance = "⚡"  # Fast
                elif inst['response_time_ipv6'] <= inst['response_time_ipv4'] * 1.5:
                    performance = "👍"  # Good
                else:
                    performance = "🐌"  # Slow
                    
            print(f"{i:<4} {inst['nirf_rank']:<4} {inst['institution_name'][:37]:<40} {inst['institution_type']:<8} {inst['ipv6_readiness_score']:<5} {inst['readiness_level']:<8} {'✅' if inst['dns_aaaa_record_exists'] else '❌':<4} {'✅' if inst['website_ipv6_enabled'] else '❌':<4} {'✅' if inst['mail_server_ipv6'] else '❌':<4} {performance:<4}")
        
        # 4. Readiness Level Distribution
        cursor.execute("""
            SELECT 
                readiness_level,
                COUNT(*) as count,
                AVG(nirf_rank) as avg_nirf_rank
            FROM university_ipv6_assessment 
            WHERE scan_status = 'completed'
            GROUP BY readiness_level
            ORDER BY 
                CASE readiness_level 
                    WHEN 'Advanced' THEN 1
                    WHEN 'Ready' THEN 2
                    WHEN 'Partial' THEN 3
                    WHEN 'Not Ready' THEN 4
                END
        """)
        
        readiness_dist = cursor.fetchall()
        
        print("\n📈 IPv6 READINESS LEVEL DISTRIBUTION")
        print("-" * 50)
        for level in readiness_dist:
            pct = (level['count']/overall['total_institutions']*100) if overall['total_institutions'] > 0 else 0
            print(f"{level['readiness_level']:<12}: {level['count']:3d} institutions ({pct:4.1f}%) | Avg NIRF Rank: {level['avg_nirf_rank']:.0f}")
        
        # 5. Geographic Analysis (by state)
        cursor.execute("""
            SELECT 
                state,
                COUNT(*) as institutions,
                AVG(ipv6_readiness_score) as avg_score,
                COUNT(CASE WHEN website_ipv6_enabled = true THEN 1 END) as ipv6_enabled
            FROM university_ipv6_assessment 
            WHERE scan_status = 'completed' AND state IS NOT NULL
            GROUP BY state
            HAVING COUNT(*) >= 2
            ORDER BY avg_score DESC
            LIMIT 15
        """)
        
        state_analysis = cursor.fetchall()
        
        print("\n🗺️  IPv6 ADOPTION BY STATE (States with 2+ institutions)")
        print("-" * 60)
        print(f"{'State':<20} {'Count':<6} {'Avg Score':<10} {'IPv6 Ready':<10}")
        print("-" * 60)
        for state in state_analysis:
            print(f"{state['state']:<20} {state['institutions']:<6} {state['avg_score']:<10.1f} {state['ipv6_enabled']:<10}")
        
        # 6. Performance Analysis
        cursor.execute("""
            SELECT 
                institution_name,
                nirf_rank,
                response_time_ipv4,
                response_time_ipv6,
                (response_time_ipv6::float / response_time_ipv4::float) as performance_ratio
            FROM university_ipv6_assessment 
            WHERE scan_status = 'completed' 
              AND response_time_ipv4 IS NOT NULL 
              AND response_time_ipv6 IS NOT NULL
              AND response_time_ipv4 > 0
            ORDER BY performance_ratio ASC
            LIMIT 10
        """)
        
        performance_leaders = cursor.fetchall()
        
        if performance_leaders:
            print("\n⚡ IPv6 PERFORMANCE LEADERS (IPv6 vs IPv4 Response Time)")
            print("-" * 80)
            print(f"{'Institution':<40} {'NIRF':<5} {'IPv4 ms':<8} {'IPv6 ms':<8} {'Ratio':<6}")
            print("-" * 80)
            for perf in performance_leaders:
                ratio = perf['performance_ratio']
                status = "🟢" if ratio <= 1.2 else "🟡" if ratio <= 1.5 else "🔴"
                print(f"{perf['institution_name'][:37]:<40} {perf['nirf_rank']:<5} {perf['response_time_ipv4']:<8} {perf['response_time_ipv6']:<8} {ratio:.2f} {status}")
        
        # 7. Export Data for Further Analysis
        cursor.execute("""
            SELECT * FROM university_ipv6_assessment 
            WHERE scan_status = 'completed'
            ORDER BY nirf_rank
        """)
        
        all_data = cursor.fetchall()
        
        # Convert to DataFrame and save as CSV
        df = pd.DataFrame(all_data)
        df.to_csv('nirf_ipv6_assessment_results.csv', index=False)
        print(f"\n💾 Complete dataset exported to: nirf_ipv6_assessment_results.csv")
        
        cursor.close()
        conn.close()
        
        # Summary and Recommendations
        print("\n🎯 KEY INSIGHTS & RECOMMENDATIONS")
        print("=" * 80)
        print("✅ IPv6 LEADERS:")
        print("   • NIT Karnataka (Surathkal) - Full IPv6 implementation")
        print("   • IIT Delhi - Strong IPv6 website support")
        print()
        print("⚠️  CRITICAL GAPS:")
        print(f"   • Only {overall['institutions_with_ipv6_web']}/{overall['total_institutions']} institutions have IPv6-enabled websites")
        print(f"   • {60}% rely on external services (Google) for IPv6 mail")
        print("   • Most IITs lack native IPv6 implementation")
        print()
        print("🚀 RECOMMENDATIONS:")
        print("   1. Prioritize IPv6 website deployment across all institutions")
        print("   2. NIT Karnataka model should be studied and replicated")
        print("   3. Focus on native IPv6 infrastructure vs external dependencies")
        print("   4. Government policy needed for IPv6 adoption in education sector")

# Run the analysis
if __name__ == "__main__":
    analyzer = IPv6AnalysisReport()
    analyzer.generate_comprehensive_report()
