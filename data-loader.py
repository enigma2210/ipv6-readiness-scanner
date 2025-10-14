import json
import psycopg2
from psycopg2.extras import RealDictCursor
from urllib.parse import urlparse
import os
from dotenv import load_dotenv
import sys

class JSONToPostgreSQL:
    def __init__(self):
        load_dotenv()
        self.db_config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'database': os.getenv('DB_NAME', 'nirf_ipv6_db'),
            'user': os.getenv('DB_USER', 'postgres'),
            'password': os.getenv('DB_PASSWORD'),
            'port': os.getenv('DB_PORT', '5432')
        }
        
        # Test database connection
        self.test_connection()
    
    def test_connection(self):
        """Test database connection"""
        try:
            conn = psycopg2.connect(**self.db_config)
            print("✅ Database connection successful!")
            conn.close()
        except Exception as e:
            print(f"❌ Database connection failed: {e}")
            print("Please check your .env file and database credentials")
            sys.exit(1)
    
    def extract_domain_from_website(self, website_url):
        """Extract clean domain from website URL"""
        if not website_url or website_url.strip() == '':
            return None
        
        try:
            # Clean the URL
            website_url = website_url.strip()
            
            # Add protocol if missing
            if not website_url.startswith(('http://', 'https://')):
                website_url = f"https://{website_url}"
            
            parsed = urlparse(website_url)
            domain = parsed.netloc.lower()
            
            # Remove 'www.' prefix if present
            if domain.startswith('www.'):
                domain = domain[4:]
            
            return domain
        except Exception as e:
            print(f"Error parsing URL {website_url}: {e}")
            return None
    
    def determine_institution_type(self, name):
        """Determine institution type based on name"""
        name_lower = name.lower()
        
        if 'iit' in name_lower or 'indian institute of technology' in name_lower:
            return 'IIT'
        elif 'nit' in name_lower or 'national institute of technology' in name_lower:
            return 'NIT'
        elif 'iiit' in name_lower or 'indian institute of information technology' in name_lower:
            return 'IIIT'
        elif any(word in name_lower for word in ['government', 'state', 'university']):
            return 'Government'
        else:
            return 'Private'
    
    def load_json_to_database(self, json_file_path):
        """Load JSON data into PostgreSQL database"""
        
        # Check if JSON file exists
        if not os.path.exists(json_file_path):
            print(f"❌ JSON file not found: {json_file_path}")
            return False
        
        # Read JSON file
        try:
            with open(json_file_path, 'r', encoding='utf-8') as file:
                colleges_data = json.load(file)
            print(f"✅ JSON file loaded successfully. Found {len(colleges_data)} colleges.")
        except Exception as e:
            print(f"❌ Error reading JSON file: {e}")
            return False
        
        # Connect to database
        try:
            conn = psycopg2.connect(**self.db_config)
            cursor = conn.cursor()
            print("✅ Connected to database successfully.")
        except Exception as e:
            print(f"❌ Database connection error: {e}")
            return False
        
        # Prepare insert query
        insert_query = """
        INSERT INTO university_ipv6_assessment 
        (institution_name, institution_type, nirf_category, nirf_rank, 
         nirf_score, website_domain, official_website, scan_status, created_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
        ON CONFLICT (institution_name) DO UPDATE SET
            nirf_rank = EXCLUDED.nirf_rank,
            nirf_score = EXCLUDED.nirf_score,
            website_domain = EXCLUDED.website_domain,
            official_website = EXCLUDED.official_website,
            updated_at = CURRENT_TIMESTAMP
        """
        
        inserted_count = 0
        error_count = 0
        
        print("\n📊 Processing colleges...")
        print("-" * 80)
        
        for i, college in enumerate(colleges_data, 1):
            try:
                # Extract data from JSON (adjust field names based on your JSON structure)
                name = college.get('name', college.get('institution_name', ''))
                rank = college.get('rank', college.get('nirf_rank', 0))
                score = college.get('score', college.get('nirf_score', 0.0))
                website = college.get('website', college.get('official_website', ''))
                
                # Extract domain from website
                domain = self.extract_domain_from_website(website)
                
                # Determine institution type
                inst_type = self.determine_institution_type(name)
                
                # Clean website URL
                clean_website = website if website and not website.startswith(('http://', 'https://')) else f"https://{website}" if website else ""
                
                # Execute insert
                cursor.execute(insert_query, (
                    name,
                    inst_type,
                    'Engineering',
                    int(rank) if rank else None,
                    float(score) if score else 0.0,
                    domain,
                    clean_website,
                    'pending'
                ))
                
                inserted_count += 1
                print(f"✅ {i:3d}. {name[:50]:<50} | Rank: {rank:3d} | Domain: {domain or 'N/A'}")
                
            except Exception as e:
                error_count += 1
                print(f"❌ {i:3d}. Error processing {college.get('name', 'Unknown')}: {e}")
                continue
        
        # Commit changes
        try:
            conn.commit()
            print("\n" + "="*80)
            print(f"🎉 DATABASE LOADING COMPLETED!")
            print(f"✅ Successfully inserted: {inserted_count} colleges")
            print(f"❌ Errors encountered: {error_count} colleges")
            print(f"📊 Total processed: {len(colleges_data)} colleges")
            print("="*80)
            
        except Exception as e:
            conn.rollback()
            print(f"❌ Error committing to database: {e}")
            return False
        
        finally:
            cursor.close()
            conn.close()
        
        return True
    
    def verify_data_loaded(self):
        """Verify that data was loaded correctly"""
        try:
            conn = psycopg2.connect(**self.db_config)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Get basic statistics
            cursor.execute("SELECT COUNT(*) as total FROM university_ipv6_assessment")
            total = cursor.fetchone()['total']
            
            cursor.execute("SELECT COUNT(*) as with_domains FROM university_ipv6_assessment WHERE website_domain IS NOT NULL")
            with_domains = cursor.fetchone()['with_domains']
            
            cursor.execute("SELECT institution_type, COUNT(*) as count FROM university_ipv6_assessment GROUP BY institution_type ORDER BY count DESC")
            type_breakdown = cursor.fetchall()
            
            print("\n📊 DATABASE VERIFICATION:")
            print("-" * 40)
            print(f"Total colleges loaded: {total}")
            print(f"Colleges with domains: {with_domains}")
            print(f"Domain coverage: {(with_domains/total*100):.1f}%")
            print("\nInstitution type breakdown:")
            for row in type_breakdown:
                print(f"  {row['institution_type']}: {row['count']}")
            
            # Show top 10 colleges
            cursor.execute("SELECT institution_name, nirf_rank, website_domain FROM university_ipv6_assessment ORDER BY nirf_rank LIMIT 10")
            top_colleges = cursor.fetchall()
            
            print("\n🏆 Top 10 Colleges Loaded:")
            print("-" * 80)
            for college in top_colleges:
                print(f"Rank {college['nirf_rank']:2d}: {college['institution_name'][:45]:<45} | {college['website_domain'] or 'No domain'}")
            
            cursor.close()
            conn.close()
            
        except Exception as e:
            print(f"❌ Error verifying data: {e}")

# Main execution
if __name__ == "__main__":
    print("🚀 NIRF IPv6 Database Loader")
    print("="*50)
    
    # Initialize loader
    loader = JSONToPostgreSQL()
    
    # Get JSON file path from user
    json_file = input("📁 Enter the path to your JSON file (or press Enter for 'nirf_colleges.json'): ").strip()
    
    if not json_file:
        json_file = 'nirf_colleges.json'
    
    # Load data
    success = loader.load_json_to_database(json_file)
    
    if success:
        # Verify loaded data
        loader.verify_data_loaded()
        
        print("\n🎯 NEXT STEPS:")
        print("1. Your data is now loaded in PostgreSQL!")
        print("2. You can view it in pgAdmin4")
        print("3. Ready to run IPv6 scanning!")
    else:
        print("\n❌ Loading failed. Please check errors above.")
