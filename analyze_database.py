"""Analyze the populated database and generate metrics."""

import sqlite3
import json
from pathlib import Path
from datetime import datetime

def analyze_database():
    """Analyze the CRM database and print metrics."""
    db_path = Path("./data/crm.db")
    
    if not db_path.exists():
        print("Error: Database file not found at", db_path)
        return
    
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    print("\n" + "="*80)
    print("MCP CRM SERVER DATABASE ANALYSIS")
    print("="*80)
    print(f"\nAnalysis Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Get table info
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    
    print("\n**Database Tables:**")
    for table in tables:
        print(f"  - {table['name']}")
    
    # User statistics
    cursor.execute("SELECT COUNT(*) as count FROM users")
    user_count = cursor.fetchone()['count']
    
    print(f"\n**User Statistics:**")
    print(f"  Total Users: {user_count}")
    
    if user_count > 0:
        # Get detailed user information
        cursor.execute("""
            SELECT 
                id, 
                name, 
                email, 
                description, 
                created_at,
                LENGTH(description) as desc_length
            FROM users 
            ORDER BY id
        """)
        users = cursor.fetchall()
        
        print(f"\n**User Details:**")
        print("-" * 80)
        print(f"{'ID':<5} {'Name':<20} {'Email':<30} {'Description Length':<20}")
        print("-" * 80)
        
        for user in users:
            name = user['name'][:20]
            email = user['email'][:28]
            desc_len = user['desc_length']
            print(f"{user['id']:<5} {name:<20} {email:<30} {desc_len:<20}")
        
        print("-" * 80)
        
        # Statistics about descriptions
        cursor.execute("""
            SELECT 
                AVG(LENGTH(description)) as avg_length,
                MIN(LENGTH(description)) as min_length,
                MAX(LENGTH(description)) as max_length
            FROM users
        """)
        stats = cursor.fetchone()
        
        print(f"\n**Description Statistics:**")
        print(f"  Average Description Length: {stats['avg_length']:.1f} characters")
        print(f"  Minimum Description Length: {stats['min_length']} characters")
        print(f"  Maximum Description Length: {stats['max_length']} characters")
        
        # Print full user data as JSON
        print(f"\n**User Data (JSON):**")
        print("-" * 80)
        for user in users:
            user_data = {
                'id': user['id'],
                'name': user['name'],
                'email': user['email'],
                'description': user['description'],
                'created_at': user['created_at']
            }
            print(json.dumps(user_data, indent=2, ensure_ascii=False))
            print()
    
    # Check FAISS index
    faiss_index_path = Path("./faiss_index/users.index")
    
    print(f"\n**Vector Store Information:**")
    if faiss_index_path.exists():
        size_mb = faiss_index_path.stat().st_size / (1024 * 1024)
        print(f"  FAISS Index Path: {faiss_index_path}")
        print(f"  Index File Size: {size_mb:.2f} MB")
        print(f"  Index Exists: Yes")
    else:
        print(f"  FAISS Index Path: {faiss_index_path}")
        print(f"  Index Exists: No")
    
    # Database file size
    db_size_mb = db_path.stat().st_size / (1024 * 1024)
    print(f"\n**Database File Information:**")
    print(f"  Database Path: {db_path}")
    print(f"  Database Size: {db_size_mb:.2f} MB")
    
    conn.close()
    
    print("\n" + "="*80)
    print("ANALYSIS COMPLETE")
    print("="*80 + "\n")

if __name__ == "__main__":
    analyze_database()
