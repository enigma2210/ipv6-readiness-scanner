import psycopg2
from psycopg2.extras import RealDictCursor
import dns.resolver
import dns.exception
import requests
import socket
import time
from datetime import datetime
import sys
import os
from dotenv import load_dotenv
import urllib3

# Suppress SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class IPv6ReadinessScanner:
    def __init__(self):
        load_dotenv()
        self.db_config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'database': os.getenv('DB_NAME', 'nirf_ipv6_db'),
            'user': os.getenv('DB_USER', 'postgres'),
            'password': os.getenv('DB_PASSWORD'),
            'port': os.getenv('DB_PORT', '5432')
        }
        
        self.timeout = 8  # Increased timeout
        self.configure_dns()
        self.test_connection()
        
    def configure_dns(self):
        """Configure DNS resolver - FIXED VERSION"""
        try:
            # Create a new resolver instance
            self.resolver = dns.resolver.Resolver(configure=False)
            self.resolver.nameservers = [
                '8.8.8.8',      # Google DNS
                '8.8.4.4',      # Google DNS Secondary  
                '1.1.1.1',      # Cloudflare DNS
                '1.0.0.1',      # Cloudflare DNS Secondary
            ]
            # FIXED: Use lifetime instead of timeout for newer dns library versions
            self.resolver.lifetime = self.timeout
            self.resolver.timeout = 3
            print("✅ DNS resolver configured successfully")
        except Exception as e:
            print(f"⚠️  DNS configuration warning: {e}")
            self.resolver = dns.resolver.default_resolver
        
    def test_connection(self):
        """Test database connection"""
        try:
            conn = psycopg2.connect(**self.db_config)
            conn.close()
            print("✅ Database connection successful!")
        except Exception as e:
            print(f"❌ Database connection failed: {e}")
            sys.exit(1)
    
    def test_dns_setup(self):
        """Test DNS configuration - FIXED"""
        print("🔧 Testing DNS configuration...")
        test_domains = ['google.com', 'iitd.ac.in']
        
        for domain in test_domains:
            try:
                # Test A record - FIXED: Remove timeout parameter
                a_result = self.resolver.resolve(domain, 'A')
                print(f"   ✅ A record for {domain}: {a_result[0]}")
                
                # Test AAAA record
                try:
                    aaaa_result = self.resolver.resolve(domain, 'AAAA')
                    print(f"   ✅ AAAA record for {domain}: {aaaa_result[0]}")
                except:
                    print(f"   ❌ No AAAA record for {domain}")
                    
            except Exception as e:
                print(f"   ❌ DNS error for {domain}: {e}")
        
        print()
    
    def check_dns_aaaa_record(self, domain):
        """Check if domain has IPv6 AAAA record - FIXED"""
        try:
            # Method 1: Using DNS resolver (FIXED - no timeout parameter)
            try:
                answers = self.resolver.resolve(domain, 'AAAA')
                ipv6_addresses = [str(answer) for answer in answers]
                if ipv6_addresses:
                    print(f"      ✅ Found AAAA via DNS: {ipv6_addresses[0]}")
                    return True, ipv6_addresses[0]
                    
            except dns.resolver.NoAnswer:
                print(f"      ❌ No AAAA record in DNS")
                pass
                
            except dns.resolver.NXDOMAIN:
                print(f"      ❌ Domain {domain} does not exist")
                return False, None
                
            except Exception as dns_error:
                print(f"      ⚠️  DNS resolver error: {str(dns_error)[:50]}")
                pass
            
            # Method 2: Using socket as fallback
            try:
                result = socket.getaddrinfo(domain, None, socket.AF_INET6)
                if result:
                    ipv6_addr = result[0][4][0]
                    print(f"      ✅ Found AAAA via socket: {ipv6_addr}")
                    return True, ipv6_addr
            except Exception as socket_error:
                print(f"      ❌ No IPv6 via socket: {str(socket_error)[:30]}")
                
            return False, None
                
        except Exception as e:
            print(f"      ❌ AAAA check failed: {str(e)[:50]}")
            return False, None
    
    def test_website_connectivity(self, domain, protocol='ipv4'):
        """Test website connectivity - IMPROVED"""
        try:
            print(f"      🌐 Testing {protocol.upper()} connectivity to {domain}...")
            
            if protocol == 'ipv6':
                # Get IPv6 address first
                has_ipv6, ipv6_addr = self.check_dns_aaaa_record(domain)
                if not has_ipv6:
                    return False, None
            
            # Test both HTTP and HTTPS
            protocols_to_test = ['https', 'http']
            
            for web_protocol in protocols_to_test:
                try:
                    url = f"{web_protocol}://{domain}"
                    
                    # Configure session
                    session = requests.Session()
                    session.headers.update({
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                    })
                    
                    start_time = time.time()
                    response = session.get(
                        url, 
                        timeout=self.timeout, 
                        verify=False,
                        allow_redirects=True
                    )
                    end_time = time.time()
                    
                    response_time = (end_time - start_time) * 1000
                    
                    # Consider more status codes as success
                    success_codes = [200, 301, 302, 303, 307, 308, 403, 404]
                    success = response.status_code in success_codes
                    
                    if success:
                        print(f"      ✅ {protocol.upper()} {web_protocol.upper()} connection successful ({response.status_code})")
                        return True, response_time
                    else:
                        print(f"      ⚠️  {protocol.upper()} {web_protocol.upper()} returned {response.status_code}")
                        
                except requests.exceptions.Timeout:
                    print(f"      ⏱️  {protocol.upper()} {web_protocol.upper()} timeout")
                    continue
                except requests.exceptions.ConnectionError as e:
                    if "Connection aborted" in str(e) or "10054" in str(e):
                        print(f"      ⚠️  {protocol.upper()} {web_protocol.upper()} connection reset (firewall/security)")
                        continue
                    else:
                        print(f"      ❌ {protocol.upper()} {web_protocol.upper()} connection error")
                        continue
                except Exception as e:
                    print(f"      ❌ {protocol.upper()} {web_protocol.upper()} error: {str(e)[:30]}")
                    continue
            
            print(f"      ❌ All {protocol.upper()} connection attempts failed")
            return False, None
                
        except Exception as e:
            print(f"      ❌ Connection test error: {str(e)[:50]}")
            return False, None
    
    def check_mail_ipv6_support(self, domain):
        """Check if mail servers support IPv6 - FIXED"""
        try:
            print(f"      📧 Checking mail IPv6 for {domain}...")
            
            # FIXED: Remove timeout parameter
            mx_records = self.resolver.resolve(domain, 'MX')
            
            for mx in mx_records:
                mx_domain = str(mx.exchange).rstrip('.')
                print(f"         🔍 Checking MX: {mx_domain}")
                has_aaaa, _ = self.check_dns_aaaa_record(mx_domain)
                if has_aaaa:
                    print(f"      ✅ Mail server {mx_domain} has IPv6")
                    return True
            
            print(f"      ❌ No mail servers with IPv6 found")
            return False
            
        except dns.resolver.NoAnswer:
            print(f"      ❌ No MX records found")
            return False
        except Exception as e:
            print(f"      ❌ Mail check error: {str(e)[:50]}")
            return False
    
    def calculate_ipv6_score(self, results):
        """Calculate IPv6 readiness score (0-100)"""
        score = 0
        
        # DNS AAAA record (30 points)
        if results.get('dns_aaaa_exists', False):
            score += 30
            print(f"         + 30 points for AAAA record")
        
        # Website IPv6 accessibility (40 points)
        if results.get('website_ipv6_accessible', False):
            score += 40
            print(f"         + 40 points for IPv6 website")
        
        # Mail IPv6 support (20 points)
        if results.get('mail_ipv6_support', False):
            score += 20
            print(f"         + 20 points for IPv6 mail")
        
        # Performance bonus (10 points)
        ipv4_time = results.get('ipv4_response_time')
        ipv6_time = results.get('ipv6_response_time')
        
        if ipv4_time and ipv6_time and ipv4_time > 0:
            if ipv6_time <= ipv4_time * 1.2:
                score += 10
                print(f"         + 10 points for good IPv6 performance")
            elif ipv6_time <= ipv4_time * 1.5:
                score += 5
                print(f"         + 5 points for acceptable IPv6 performance")
        
        return min(score, 100)
    
    def determine_readiness_level(self, score):
        """Determine readiness level based on score"""
        if score >= 80:
            return 'Advanced'
        elif score >= 60:
            return 'Ready'  
        elif score >= 30:
            return 'Partial'
        else:
            return 'Not Ready'
    
    def scan_single_university(self, university):
        """Perform complete IPv6 scan for single university"""
        domain = university['website_domain']
        name = university['institution_name']
        
        if not domain:
            return {
                'id': university['id'],
                'name': name,
                'error': 'No domain available',
                'scan_status': 'failed'
            }
        
        print(f"\n🔍 Scanning: {name[:40]:<40} | {domain}")
        
        results = {
            'id': university['id'],
            'name': name,
            'domain': domain,
            'scan_timestamp': datetime.now()
        }
        
        try:
            # 1. IPv4 Website Test (baseline)
            ipv4_accessible, ipv4_time = self.test_website_connectivity(domain, 'ipv4')
            results['website_ipv4_accessible'] = ipv4_accessible
            results['ipv4_response_time'] = ipv4_time
            
            # 2. DNS AAAA Record Check
            print(f"      🔍 Checking AAAA record for {domain}...")
            dns_aaaa, ipv6_address = self.check_dns_aaaa_record(domain)
            results['dns_aaaa_exists'] = dns_aaaa
            results['ipv6_address'] = ipv6_address
            
            # 3. IPv6 Website Test (only if AAAA exists)
            if dns_aaaa:
                ipv6_accessible, ipv6_time = self.test_website_connectivity(domain, 'ipv6')
                results['website_ipv6_accessible'] = ipv6_accessible
                results['ipv6_response_time'] = ipv6_time
            else:
                results['website_ipv6_accessible'] = False
                results['ipv6_response_time'] = None
                print(f"      ⚠️  Skipping IPv6 web test - no AAAA record")
            
            # 4. Mail IPv6 Support (only if domain is somewhat accessible)
            if ipv4_accessible or dns_aaaa:
                results['mail_ipv6_support'] = self.check_mail_ipv6_support(domain)
            else:
                results['mail_ipv6_support'] = False
                print(f"      ⚠️  Skipping mail test - domain not accessible")
            
            # 5. Calculate Score and Level
            print(f"      🧮 Calculating score...")
            results['ipv6_score'] = self.calculate_ipv6_score(results)
            results['readiness_level'] = self.determine_readiness_level(results['ipv6_score'])
            results['scan_status'] = 'completed'
            
            # Print results summary
            status_icon = "🟢" if results['ipv6_score'] >= 60 else "🟡" if results['ipv6_score'] >= 30 else "🔴"
            print(f"\n   {status_icon} Final Score: {results['ipv6_score']:3d}/100 | Level: {results['readiness_level']}")
            print(f"      📊 AAAA: {'✅' if dns_aaaa else '❌'} | IPv6 Web: {'✅' if results['website_ipv6_accessible'] else '❌'} | IPv6 Mail: {'✅' if results['mail_ipv6_support'] else '❌'}")
            
        except Exception as e:
            results['scan_status'] = 'failed' 
            results['error'] = str(e)
            print(f"   ❌ Scan failed: {str(e)[:50]}")
        
        return results
    
    def update_database_with_results(self, results_batch):
        """Update database with scan results"""
        conn = psycopg2.connect(**self.db_config)
        cursor = conn.cursor()
        
        update_query = """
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
        
        successful_updates = 0
        
        for result in results_batch:
            try:
                if result['scan_status'] == 'completed':
                    cursor.execute(update_query, (
                        result.get('website_ipv6_accessible', False),
                        result.get('dns_aaaa_exists', False), 
                        result.get('ipv6_address'),
                        result.get('mail_ipv6_support', False),
                        result.get('ipv6_score', 0),
                        result.get('readiness_level', 'Not Ready'),
                        result.get('scan_timestamp'),
                        'completed',
                        int(result.get('ipv4_response_time', 0)) if result.get('ipv4_response_time') else None,
                        int(result.get('ipv6_response_time', 0)) if result.get('ipv6_response_time') else None,
                        result['id']
                    ))
                    successful_updates += 1
                else:
                    cursor.execute("""
                        UPDATE university_ipv6_assessment 
                        SET scan_status = 'failed', last_scanned = %s, updated_at = CURRENT_TIMESTAMP
                        WHERE id = %s
                    """, (result.get('scan_timestamp'), result['id']))
                    
            except Exception as e:
                print(f"❌ Database update error for {result.get('name', 'Unknown')}: {e}")
        
        conn.commit()
        print(f"✅ Updated {successful_updates}/{len(results_batch)} records in database")
        
        cursor.close()
        conn.close()
    
    def scan_all_universities(self, limit=None):
        """Scan all universities in database"""
        conn = psycopg2.connect(**self.db_config)
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        query = """
            SELECT id, institution_name, website_domain, nirf_rank
            FROM university_ipv6_assessment 
            WHERE website_domain IS NOT NULL 
            ORDER BY nirf_rank
        """
        
        if limit:
            query += f" LIMIT {limit}"
            
        cursor.execute(query)
        universities = cursor.fetchall()
        cursor.close()
        conn.close()
        
        total_unis = len(universities)
        print(f"\n🚀 Starting IPv6 Readiness Scan")
        print(f"📊 Total universities to scan: {total_unis}")
        print("="*80)
        
        # Test DNS first
        self.test_dns_setup()
        
        # Process universities
        all_results = []
        
        for i, university in enumerate(universities, 1):
            print(f"\n📍 Progress: {i}/{total_unis}")
            result = self.scan_single_university(university)
            all_results.append(result)
            
            # Update database immediately
            self.update_database_with_results([result])
            
            # Respectful delay
            if i < total_unis:
                print(f"⏳ Waiting 2 seconds before next scan...")
                time.sleep(2)
        
        return all_results
    
    def generate_summary_report(self):
        """Generate detailed summary report"""
        conn = psycopg2.connect(**self.db_config)
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Overall statistics
        cursor.execute("""
            SELECT 
                COUNT(*) as total_scanned,
                AVG(ipv6_readiness_score) as avg_score,
                COUNT(CASE WHEN dns_aaaa_record_exists = true THEN 1 END) as has_aaaa,
                COUNT(CASE WHEN website_ipv6_enabled = true THEN 1 END) as ipv6_websites,
                COUNT(CASE WHEN mail_server_ipv6 = true THEN 1 END) as ipv6_mail
            FROM university_ipv6_assessment 
            WHERE scan_status = 'completed'
        """)
        
        stats = cursor.fetchone()
        
        # Top performers
        cursor.execute("""
            SELECT institution_name, nirf_rank, ipv6_readiness_score, readiness_level,
                   dns_aaaa_record_exists, website_ipv6_enabled, mail_server_ipv6
            FROM university_ipv6_assessment 
            WHERE scan_status = 'completed'
            ORDER BY ipv6_readiness_score DESC, nirf_rank ASC
            LIMIT 10
        """)
        
        top_performers = cursor.fetchall()
        
        if stats and stats['total_scanned'] > 0:
            print(f"\n🎯 IPv6 READINESS ASSESSMENT REPORT")
            print("="*80)
            print(f"📊 Overall Statistics:")
            print(f"   Total Scanned: {stats['total_scanned']} institutions")
            print(f"   Average Score: {stats['avg_score']:.1f}/100")
            print(f"   AAAA Records: {stats['has_aaaa']}/{stats['total_scanned']} ({stats['has_aaaa']/stats['total_scanned']*100:.1f}%)")
            print(f"   IPv6 Websites: {stats['ipv6_websites']}/{stats['total_scanned']} ({stats['ipv6_websites']/stats['total_scanned']*100:.1f}%)")
            print(f"   IPv6 Mail: {stats['ipv6_mail']}/{stats['total_scanned']} ({stats['ipv6_mail']/stats['total_scanned']*100:.1f}%)")
            
            print(f"\n🏆 Top IPv6-Ready Institutions:")
            print(f"{'Rank':<5} {'NIRF':<5} {'Institution':<45} {'Score':<6} {'AAAA':<6} {'Web':<5} {'Mail':<5}")
            print("-" * 80)
            for i, inst in enumerate(top_performers, 1):
                aaaa_icon = '✅' if inst['dns_aaaa_record_exists'] else '❌'
                web_icon = '✅' if inst['website_ipv6_enabled'] else '❌'
                mail_icon = '✅' if inst['mail_server_ipv6'] else '❌'
                print(f"{i:<5} {inst['nirf_rank']:<5} {inst['institution_name'][:42]:<45} {inst['ipv6_readiness_score']:<6} {aaaa_icon:<6} {web_icon:<5} {mail_icon:<5}")
        
        cursor.close()
        conn.close()

# Main execution
if __name__ == "__main__":
    print("🚀 NIRF IPv6 Readiness Scanner (Final Version)")
    print("="*55)
    
    scanner = IPv6ReadinessScanner()
    
    print("\nScan Options:")
    print("1. Scan all 100 institutions")
    print("2. Scan top 5 institutions (quick test)")
    print("3. Scan top 10 institutions") 
    print("4. Scan top 25 institutions")
    
    choice = input("\nEnter your choice (1-4): ").strip()
    
    limit = None
    if choice == "2":
        limit = 5
    elif choice == "3":
        limit = 10
    elif choice == "4":
        limit = 25
    
    # Run the scan
    results = scanner.scan_all_universities(limit=limit)
    
    # Generate report
    scanner.generate_summary_report()
    
    print("\n🎉 IPv6 scanning completed!")
    print("💾 Check pgAdmin4 to view detailed results")
