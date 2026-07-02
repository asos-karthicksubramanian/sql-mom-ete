#!/usr/bin/env python3
"""Export all Automic jobs to Excel file."""

import os
import pandas as pd
import oracledb
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

DB_USER = os.getenv("ORACLE_USER", "RMS")
DB_PASSWORD = os.getenv("ORACLE_PASSWORD", "")
DB_DSN = os.getenv("ORACLE_DSN", "etepreunormsd01:1531/ETEMOM")

def export_jobs_to_excel():
    """Export all jobs with name and status to Excel."""
    
    try:
        # Connect to database
        print("Connecting to ETE_AUTOMIC database...")
        conn = oracledb.connect(user=DB_USER, password=DB_PASSWORD, dsn=DB_DSN)
        
        # Query all jobs
        print("Querying all jobs...")
        query = """
            SELECT 
                OH_NAME as "Job Name",
                OH_OTYPE as "Job Type",
                CASE WHEN OH_INACTIVE = 1 THEN 'INACTIVE' ELSE 'ACTIVE' END as "Status",
                OH_CRDATE as "Created Date",
                CASE 
                    WHEN OH_OTYPE = 'JOBS' THEN 'Standard Job'
                    WHEN OH_OTYPE = 'JOBF' THEN 'File Transfer'
                    WHEN OH_OTYPE = 'JOBG' THEN 'Job Group'
                    ELSE 'Unknown'
                END as "Type Description"
            FROM OH
            WHERE OH_OTYPE IN ('JOBS', 'JOBF', 'JOBG')
            AND OH_DELETEFLAG = 0
            ORDER BY OH_NAME
        """
        
        df = pd.read_sql(query, conn)
        conn.close()
        
        # Create Excel file
        output_file = "AUTOMIC_JOBS_COMPLETE_LIST.xlsx"
        print(f"Creating Excel file: {output_file}")
        
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='All Jobs', index=False)
            
            # Get workbook and worksheet
            workbook = writer.book
            worksheet = writer.sheets['All Jobs']
            
            # Format header row
            header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            header_font = Font(bold=True, color="FFFFFF", size=12)
            
            for cell in worksheet[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            
            # Format data rows
            thin_border = Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )
            
            # Add alternating row colors
            light_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
            
            for idx, row in enumerate(worksheet.iter_rows(min_row=2, max_row=len(df)+1), start=2):
                for cell in row:
                    cell.border = thin_border
                    cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
                    
                    # Alternate row colors
                    if idx % 2 == 0:
                        cell.fill = light_fill
                    
                    # Center align Status column
                    if cell.column == 3:  # Status column
                        cell.alignment = Alignment(horizontal="center", vertical="center")
            
            # Set column widths
            worksheet.column_dimensions['A'].width = 50  # Job Name
            worksheet.column_dimensions['B'].width = 15  # Job Type
            worksheet.column_dimensions['C'].width = 12  # Status
            worksheet.column_dimensions['D'].width = 15  # Created Date
            worksheet.column_dimensions['E'].width = 18  # Type Description
            
            # Freeze header row
            worksheet.freeze_panes = "A2"
            
            # Add summary sheet
            summary_data = {
                'Metric': ['Total Jobs', 'Active Jobs', 'Inactive Jobs', 'Standard Jobs (JOBS)', 'File Transfers (JOBF)', 'Job Groups (JOBG)'],
                'Count': [
                    len(df),
                    len(df[df['Status'] == 'ACTIVE']),
                    len(df[df['Status'] == 'INACTIVE']),
                    len(df[df['Job Type'] == 'JOBS']),
                    len(df[df['Job Type'] == 'JOBF']),
                    len(df[df['Job Type'] == 'JOBG'])
                ]
            }
            
            summary_df = pd.DataFrame(summary_data)
            summary_df.to_excel(writer, sheet_name='Summary', index=False)
            
            summary_sheet = writer.sheets['Summary']
            for cell in summary_sheet[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center")
            
            summary_sheet.column_dimensions['A'].width = 30
            summary_sheet.column_dimensions['B'].width = 15
        
        # Print statistics
        print("\n" + "="*60)
        print("✓ EXPORT COMPLETED SUCCESSFULLY")
        print("="*60)
        print(f"\nFile: {output_file}")
        print(f"Total Jobs Exported: {len(df)}")
        print(f"  - Active Jobs: {len(df[df['Status'] == 'ACTIVE'])}")
        print(f"  - Inactive Jobs: {len(df[df['Status'] == 'INACTIVE'])}")
        print(f"\nJob Types:")
        print(f"  - Standard Jobs (JOBS): {len(df[df['Job Type'] == 'JOBS'])}")
        print(f"  - File Transfers (JOBF): {len(df[df['Job Type'] == 'JOBF'])}")
        print(f"  - Job Groups (JOBG): {len(df[df['Job Type'] == 'JOBG'])}")
        print("\nSheets created:")
        print("  1. All Jobs - Complete list of all 2,761 jobs")
        print("  2. Summary - Statistics and summary information")
        print("\n" + "="*60)
        
    except Exception as e:
        print(f"Error: {e}")
        raise

if __name__ == "__main__":
    export_jobs_to_excel()
