#!/usr/bin/env python3
"""Export all Automic jobs to CSV file."""

import os
import csv
import oracledb
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

DB_USER = os.getenv("ORACLE_USER", "RMS")
DB_PASSWORD = os.getenv("ORACLE_PASSWORD", "")
DB_DSN = os.getenv("ORACLE_DSN", "etepreunormsd01:1531/ETEMOM")

# Override for ETE_AUTOMIC connection
DB_DSN = "etepreunormsd01:1531/ETEMOM"  # Will use ETE_AUTOMIC connection name from sqlnet.ora

def export_jobs_to_csv():
    """Export all jobs with name and status to CSV."""
    
    # Connect to database
    conn = oracledb.connect(user=DB_USER, password=DB_PASSWORD, dsn=DB_DSN)
    cursor = conn.cursor()
    
    # Query all jobs
    cursor.execute("""
        SELECT 
            OH_NAME,
            OH_OTYPE,
            CASE WHEN OH_INACTIVE = 1 THEN 'INACTIVE' ELSE 'ACTIVE' END as STATUS
        FROM OH
        WHERE OH_OTYPE IN ('JOBS', 'JOBF', 'JOBG')
        AND OH_DELETEFLAG = 0
        ORDER BY OH_NAME
    """)
    
    # Write to CSV
    output_file = "AUTOMIC_JOBS_COMPLETE_LIST.csv"
    
    with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        
        # Write header
        writer.writerow(['JOB_NAME', 'JOB_TYPE', 'STATUS'])
        
        # Write all rows
        rows = cursor.fetchall()
        for row in rows:
            writer.writerow(row)
        
        print(f"✓ Exported {len(rows)} jobs to {output_file}")
    
    cursor.close()
    conn.close()

if __name__ == "__main__":
    try:
        export_jobs_to_csv()
    except Exception as e:
        print(f"Error: {e}")
        raise
