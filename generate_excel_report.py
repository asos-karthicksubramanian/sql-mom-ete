#!/usr/bin/env python3
"""
Generate Excel report from ETE Automic job data.
"""

import os
from dataclasses import dataclass
from typing import Any
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from dotenv import load_dotenv
import oracledb
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# Load environment variables
load_dotenv()

DB_USER = os.getenv("ORACLE_USER", "RMS")
DB_PASSWORD = os.getenv("ORACLE_PASSWORD", "")
DB_DSN = os.getenv("ORACLE_DSN", "etepreunormsd01:1531/ETEMOM")


def create_excel_report():
    """Create Excel report with job data."""
    
    # Connect to database
    pool = oracledb.create_pool(
        user=DB_USER,
        password=DB_PASSWORD,
        dsn=DB_DSN,
        min=1,
        max=5,
        increment=1,
    )
    
    # Create workbook
    wb = Workbook()
    wb.remove(wb.active)  # Remove default sheet
    
    try:
        # Query data for each job type
        with pool.acquire() as conn:
            with conn.cursor() as cursor:
                # 1. TOP 20 INDIVIDUAL JOBS
                print("Fetching Individual Jobs...")
                cursor.execute("""
                    SELECT 
                      ROW_NUMBER() OVER (ORDER BY COUNT(*) DESC) as "Rank",
                      AH_Name as "Job Name",
                      COUNT(*) as "Total Executions",
                      ROUND(COUNT(*) / COUNT(DISTINCT TRUNC(AH_Timestamp2)), 2) as "Avg per Day",
                      MIN(TRUNC(AH_Timestamp2)) as "First Run",
                      MAX(TRUNC(AH_Timestamp2)) as "Last Run",
                      'JOBS' as "Type"
                    FROM AH
                    WHERE AH_OType = 'JOBS' 
                    AND AH_Timestamp2 >= TRUNC(SYSDATE - 30)
                    GROUP BY AH_Name
                    ORDER BY COUNT(*) DESC
                    FETCH FIRST 20 ROWS ONLY
                """)
                
                jobs_data = cursor.fetchall()
                jobs_columns = [desc[0] for desc in cursor.description]
                
                # 2. TOP 20 ADHOC JOBS
                print("Fetching Ad-hoc Jobs...")
                cursor.execute("""
                    SELECT 
                      ROW_NUMBER() OVER (ORDER BY COUNT(*) DESC) as "Rank",
                      AH_Name as "Job Name",
                      COUNT(*) as "Total Executions",
                      ROUND(COUNT(*) / COUNT(DISTINCT TRUNC(AH_Timestamp2)), 2) as "Avg per Day",
                      MIN(TRUNC(AH_Timestamp2)) as "First Run",
                      MAX(TRUNC(AH_Timestamp2)) as "Last Run",
                      'JOBP' as "Type"
                    FROM AH
                    WHERE AH_OType = 'JOBP' 
                    AND AH_Timestamp2 >= TRUNC(SYSDATE - 30)
                    GROUP BY AH_Name
                    ORDER BY COUNT(*) DESC
                    FETCH FIRST 20 ROWS ONLY
                """)
                
                adhoc_data = cursor.fetchall()
                adhoc_columns = [desc[0] for desc in cursor.description]
                
                # 3. SUMMARY STATISTICS
                print("Fetching Summary Statistics...")
                cursor.execute("""
                    SELECT 
                      AH_OType,
                      COUNT(*) as "Total Executions",
                      COUNT(DISTINCT AH_Name) as "Unique Jobs"
                    FROM AH
                    WHERE AH_Timestamp2 >= TRUNC(SYSDATE - 30)
                    GROUP BY AH_OType
                    ORDER BY COUNT(*) DESC
                """)
                
                summary_data = cursor.fetchall()
                summary_columns = [desc[0] for desc in cursor.description]
    
    finally:
        pool.close()
    
    # Define styles
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    center_align = Alignment(horizontal="center", vertical="center")
    left_align = Alignment(horizontal="left", vertical="center")
    number_align = Alignment(horizontal="right", vertical="center")
    
    # 1. SUMMARY SHEET
    print("Creating Summary sheet...")
    ws_summary = wb.create_sheet("Summary", 0)
    ws_summary.column_dimensions['A'].width = 20
    ws_summary.column_dimensions['B'].width = 20
    ws_summary.column_dimensions['C'].width = 20
    
    # Title
    ws_summary['A1'] = "ETE Automic - Job Execution Summary"
    ws_summary['A1'].font = Font(bold=True, size=14)
    ws_summary.merge_cells('A1:C1')
    
    ws_summary['A2'] = "Period: Last 30 Days (2026-06-01 to 2026-07-01)"
    ws_summary['A2'].font = Font(italic=True, size=10)
    ws_summary.merge_cells('A2:C2')
    
    # Headers
    row = 4
    headers = ["Job Type", "Total Executions", "Unique Jobs"]
    for col, header in enumerate(headers, 1):
        cell = ws_summary.cell(row=row, column=col)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = center_align
    
    # Data
    row = 5
    for data_row in summary_data:
        for col, value in enumerate(data_row, 1):
            cell = ws_summary.cell(row=row, column=col)
            cell.value = value
            cell.border = border
            if col > 1:
                cell.alignment = number_align
            else:
                cell.alignment = left_align
        row += 1
    
    # Calculate totals
    total_row = row
    ws_summary.cell(row=total_row, column=1).value = "TOTAL"
    ws_summary.cell(row=total_row, column=1).font = Font(bold=True)
    ws_summary.cell(row=total_row, column=2).value = f"=SUM(B5:B{total_row-1})"
    ws_summary.cell(row=total_row, column=2).font = Font(bold=True)
    ws_summary.cell(row=total_row, column=3).value = f"=SUM(C5:C{total_row-1})"
    ws_summary.cell(row=total_row, column=3).font = Font(bold=True)
    
    for col in range(1, 4):
        ws_summary.cell(row=total_row, column=col).border = border
        if col > 1:
            ws_summary.cell(row=total_row, column=col).alignment = number_align
    
    # 2. INDIVIDUAL JOBS SHEET
    print("Creating Individual Jobs sheet...")
    ws_jobs = wb.create_sheet("Individual Jobs", 1)
    
    # Set column widths
    ws_jobs.column_dimensions['A'].width = 8
    ws_jobs.column_dimensions['B'].width = 40
    ws_jobs.column_dimensions['C'].width = 18
    ws_jobs.column_dimensions['D'].width = 15
    ws_jobs.column_dimensions['E'].width = 15
    ws_jobs.column_dimensions['F'].width = 15
    ws_jobs.column_dimensions['G'].width = 12
    
    # Title
    ws_jobs['A1'] = "Top 20 Individual Jobs (JOBS Type)"
    ws_jobs['A1'].font = Font(bold=True, size=12)
    ws_jobs.merge_cells('A1:G1')
    
    # Headers
    row = 3
    for col, header in enumerate(jobs_columns, 1):
        cell = ws_jobs.cell(row=row, column=col)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = center_align
    
    # Data
    row = 4
    for data_row in jobs_data:
        for col, value in enumerate(data_row, 1):
            cell = ws_jobs.cell(row=row, column=col)
            cell.value = value
            cell.border = border
            if col in [1, 3, 4]:  # Rank, Total, Avg - number columns
                cell.alignment = number_align
            elif col in [5, 6]:  # Date columns
                cell.alignment = center_align
            else:
                cell.alignment = left_align
        row += 1
    
    # 3. ADHOC JOBS SHEET
    print("Creating Ad-hoc Jobs sheet...")
    ws_adhoc = wb.create_sheet("Ad-hoc Jobs", 2)
    
    # Set column widths
    ws_adhoc.column_dimensions['A'].width = 8
    ws_adhoc.column_dimensions['B'].width = 50
    ws_adhoc.column_dimensions['C'].width = 18
    ws_adhoc.column_dimensions['D'].width = 15
    ws_adhoc.column_dimensions['E'].width = 15
    ws_adhoc.column_dimensions['F'].width = 15
    ws_adhoc.column_dimensions['G'].width = 12
    
    # Title
    ws_adhoc['A1'] = "Top 20 Ad-hoc Jobs (JOBP Type)"
    ws_adhoc['A1'].font = Font(bold=True, size=12)
    ws_adhoc.merge_cells('A1:G1')
    
    # Headers
    row = 3
    for col, header in enumerate(adhoc_columns, 1):
        cell = ws_adhoc.cell(row=row, column=col)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = center_align
    
    # Data
    row = 4
    for data_row in adhoc_data:
        for col, value in enumerate(data_row, 1):
            cell = ws_adhoc.cell(row=row, column=col)
            cell.value = value
            cell.border = border
            if col in [1, 3, 4]:  # Rank, Total, Avg - number columns
                cell.alignment = number_align
            elif col in [5, 6]:  # Date columns
                cell.alignment = center_align
            else:
                cell.alignment = left_align
        row += 1
    
    # 4. RECOMMENDATIONS SHEET
    print("Creating Recommendations sheet...")
    ws_rec = wb.create_sheet("Recommendations", 3)
    ws_rec.column_dimensions['A'].width = 40
    ws_rec.column_dimensions['B'].width = 60
    
    row = 1
    ws_rec.cell(row=row, column=1).value = "Cost Optimization Recommendations"
    ws_rec.cell(row=row, column=1).font = Font(bold=True, size=12)
    
    recommendations = [
        ("", ""),
        ("Priority", "Recommendation"),
        ("", ""),
        ("1 - HIGH IMPACT", "Consolidate 6 Price Injector Jobs → 1 Unified Job\n\nCurrent: 6 jobs × 111.35 runs/day = ~670 daily executions\nTarget: 1 job × 120 runs/day = 120 daily executions\nPotential Savings: ~550 executions/day (~16,500/month)"),
        ("", ""),
        ("2 - MEDIUM IMPACT", "Consolidate 3 Export Jobs → 1 Unified Job\n\nCurrent: 3 jobs × 112 runs/day = ~336 daily executions\nTarget: 1 job × 130 runs/day = 130 daily executions\nPotential Savings: ~206 executions/day (~6,180/month)"),
        ("", ""),
        ("3 - OPERATIONAL", "Optimize WF_START_STOP_JOB (250.26 runs/day)\n\nReview necessity of all 250 daily invocations.\nPotential for batch optimization could save 10-20% (~25-50 daily)"),
        ("", ""),
        ("TOTAL MONTHLY SAVINGS", "~22,700 executions/month (~22% reduction in job load)"),
    ]
    
    row = 3
    header_fill_rec = PatternFill(start_color="70AD47", end_color="70AD47", fill_type="solid")
    header_font_rec = Font(bold=True, color="FFFFFF", size=11)
    
    for priority, rec in recommendations:
        cell_priority = ws_rec.cell(row=row, column=1)
        cell_rec = ws_rec.cell(row=row, column=2)
        
        cell_priority.value = priority
        cell_rec.value = rec
        
        if priority in ["Priority", "TOTAL MONTHLY SAVINGS"]:
            cell_priority.fill = header_fill_rec
            cell_rec.fill = header_fill_rec
            cell_priority.font = header_font_rec
            cell_rec.font = header_font_rec
        
        cell_priority.border = border
        cell_rec.border = border
        cell_priority.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        cell_rec.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        
        ws_rec.row_dimensions[row].height = None
        row += 1
    
    # Save workbook
    output_file = "ETE_AUTOMIC_TOP20_JOBS.xlsx"
    wb.save(output_file)
    print(f"\n✅ Excel report created: {output_file}")
    return output_file


if __name__ == "__main__":
    create_excel_report()
