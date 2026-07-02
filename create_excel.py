#!/usr/bin/env python3
"""Convert query output to formatted Excel file."""

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import re

# Read the query output file
input_file = r"c:\Users\karthick.subramanian\AppData\Roaming\Code\User\workspaceStorage\654d3fc606cf349e6c07bdd4845d0799\GitHub.copilot-chat\chat-session-resources\1ffb5f81-c6bf-45ec-aa39-a7d0ef8d8310\toolu_bdrk_01E6bgAYWHWEjCRETybnxH2n__vscode-1782989133464\content.txt"

output_file = "AUTOMIC_JOBS_COMPLETE_LIST.xlsx"

print("Reading database query results...")

# Read the file
with open(input_file, 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Parse CSV data
rows = []
for line in lines:
    line = line.strip()
    if line and not line.startswith('selected'):
        # Parse CSV with proper quote handling
        parts = []
        current = ""
        in_quotes = False
        
        for char in line:
            if char == '"':
                in_quotes = not in_quotes
            elif char == ',' and not in_quotes:
                parts.append(current.strip(' "'))
                current = ""
            else:
                current += char
        
        if current:
            parts.append(current.strip(' "'))
        
        if len(parts) >= 5:
            rows.append(parts[:5])

# Create DataFrame
columns = ["Job Name", "Job Type", "Status", "Created Date", "Type Description"]
df = pd.DataFrame(rows[1:], columns=columns) if rows else pd.DataFrame()

print(f"Parsing {len(df)} jobs...")

# Create Excel workbook
wb = Workbook()
ws = wb.active
ws.title = "All Jobs"

# Write header
for col_idx, col_name in enumerate(columns, start=1):
    cell = ws.cell(row=1, column=col_idx, value=col_name)
    cell.font = Font(bold=True, color="FFFFFF", size=11)
    cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

# Write data
thin_border = Border(
    left=Side(style='thin'),
    right=Side(style='thin'),
    top=Side(style='thin'),
    bottom=Side(style='thin')
)

light_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
status_fill_active = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
status_fill_inactive = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")

for row_idx, row_data in enumerate(df.values, start=2):
    for col_idx, value in enumerate(row_data, start=1):
        cell = ws.cell(row=row_idx, column=col_idx, value=value)
        cell.border = thin_border
        cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        
        # Alternate row colors
        if row_idx % 2 == 0:
            cell.fill = light_fill
        
        # Color status column
        if col_idx == 3:  # Status column
            cell.alignment = Alignment(horizontal="center", vertical="center")
            if value == "ACTIVE":
                cell.fill = status_fill_active
                cell.font = Font(color="006100")
            elif value == "INACTIVE":
                cell.fill = status_fill_inactive
                cell.font = Font(color="9C0006")

# Set column widths
ws.column_dimensions['A'].width = 50  # Job Name
ws.column_dimensions['B'].width = 12  # Job Type
ws.column_dimensions['C'].width = 12  # Status
ws.column_dimensions['D'].width = 15  # Created Date
ws.column_dimensions['E'].width = 20  # Type Description

# Freeze header row
ws.freeze_panes = "A2"

# Create Summary sheet
summary_ws = wb.create_sheet("Summary")

summary_data = [
    ["Metric", "Count"],
    ["Total Jobs", len(df)],
    ["Active Jobs", len(df[df["Status"] == "ACTIVE"])],
    ["Inactive Jobs", len(df[df["Status"] == "INACTIVE"])],
    ["", ""],
    ["By Job Type", ""],
    ["Standard Jobs (JOBS)", len(df[df["Job Type"] == "JOBS"])],
    ["File Transfers (JOBF)", len(df[df["Job Type"] == "JOBF"])],
    ["Job Groups (JOBG)", len(df[df["Job Type"] == "JOBG"])],
]

for row_idx, row_data in enumerate(summary_data, start=1):
    for col_idx, value in enumerate(row_data, start=1):
        cell = summary_ws.cell(row=row_idx, column=col_idx, value=value)
        cell.border = thin_border
        
        if row_idx == 1 or row_idx == 5:
            cell.font = Font(bold=True, color="FFFFFF", size=11)
            cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            cell.alignment = Alignment(horizontal="center", vertical="center")
        elif row_idx == 6:
            cell.font = Font(bold=True, size=10)
            cell.fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
        else:
            cell.alignment = Alignment(horizontal="left", vertical="center")
            if row_idx % 2 == 0 and row_idx != 5:
                cell.fill = light_fill

summary_ws.column_dimensions['A'].width = 30
summary_ws.column_dimensions['B'].width = 15

# Save workbook
wb.save(output_file)

print(f"\n{'='*60}")
print("✓ EXCEL EXPORT COMPLETED SUCCESSFULLY")
print(f"{'='*60}")
print(f"\nFile: {output_file}")
print(f"Location: c:\\Users\\karthick.subramanian\\OneDrive - ASOS.com Ltd\\Documents\\MCP\\sql-mom-ete\\")
print(f"\nTotal Jobs Exported: {len(df)}")
print(f"  - Active Jobs: {len(df[df['Status'] == 'ACTIVE'])}")
print(f"  - Inactive Jobs: {len(df[df['Status'] == 'INACTIVE'])}")
print(f"\nJob Types:")
print(f"  - Standard Jobs (JOBS): {len(df[df['Job Type'] == 'JOBS'])}")
print(f"  - File Transfers (JOBF): {len(df[df['Job Type'] == 'JOBF'])}")
print(f"  - Job Groups (JOBG): {len(df[df['Job Type'] == 'JOBG'])}")
print("\nSheets created:")
print("  1. All Jobs - Complete list with formatting")
print("  2. Summary - Statistics and overview")
print(f"\n{'='*60}")
