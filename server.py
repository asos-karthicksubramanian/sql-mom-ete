"""
SQL MOM ETE - MCP Server for Database Access

This MCP server provides tools for interacting with the ETE MOM Oracle database,
enabling LLMs to execute queries, explore schemas, and manage data.

Run with:
    uv run server.py

Or in development mode:
    uv run mcp dev server.py

Environment variables required:
    ORACLE_USER - Database username (default: RMS)
    ORACLE_PASSWORD - Database password
    ORACLE_DSN - Connection string (default: etepreunormsd01:1531/ETEMOM)
"""

import os
from dataclasses import dataclass
from typing import Any
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from dotenv import load_dotenv
import oracledb
from mcp.server.fastmcp import FastMCP, Context
from mcp.server.session import ServerSession

# Load environment variables from .env file
load_dotenv()

# Database configuration from environment
DB_USER = os.getenv("ORACLE_USER", "RMS")
DB_PASSWORD = os.getenv("ORACLE_PASSWORD", "")
DB_DSN = os.getenv("ORACLE_DSN", "etepreunormsd01:1531/ETEMOM")


# Application context for managing database connections
@dataclass
class AppContext:
    """Application context with database connection pool."""
    pool: oracledb.ConnectionPool


@asynccontextmanager
async def app_lifespan(server: FastMCP) -> AsyncIterator[AppContext]:
    """Manage application lifecycle with database connection pool."""
    # Initialize Oracle connection pool
    pool = oracledb.create_pool(
        user=DB_USER,
        password=DB_PASSWORD,
        dsn=DB_DSN,
        min=1,
        max=5,
        increment=1,
    )
    
    try:
        yield AppContext(pool=pool)
    finally:
        # Cleanup: close pool on shutdown
        pool.close()


# Create the MCP server with lifespan management
mcp = FastMCP(
    "SQL MOM ETE",
    instructions="Database access MCP server for executing SQL queries and exploring database schemas.",
    lifespan=app_lifespan,
)


@mcp.tool()
async def execute_query(
    query: str,
    ctx: Context[ServerSession, AppContext]
) -> dict[str, Any]:
    """
    Execute a SQL query against the ETE MOM Oracle database.
    
    Args:
        query: The SQL query to execute (SELECT, INSERT, UPDATE, DELETE)
        
    Returns:
        Query results as a dictionary with columns and rows
    """
    await ctx.info(f"Executing query: {query[:100]}...")
    
    pool = ctx.request_context.lifespan_context.pool
    
    with pool.acquire() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query)
            
            # Check if this is a SELECT query
            if cursor.description:
                columns = [col[0] for col in cursor.description]
                rows = cursor.fetchall()
                return {
                    "status": "success",
                    "columns": columns,
                    "rows": [list(row) for row in rows],
                    "row_count": len(rows)
                }
            else:
                # DML statement
                conn.commit()
                return {
                    "status": "success",
                    "rows_affected": cursor.rowcount,
                    "message": f"Statement executed successfully. {cursor.rowcount} rows affected."
                }


@mcp.tool()
async def list_tables(
    schema: str = "",
    ctx: Context[ServerSession, AppContext] = None
) -> list[dict[str, str]]:
    """
    List all tables in the database or a specific schema.
    
    Args:
        schema: Optional schema name to filter tables (default: current user's schema)
        
    Returns:
        List of tables with their schema and table name
    """
    pool = ctx.request_context.lifespan_context.pool
    
    with pool.acquire() as conn:
        with conn.cursor() as cursor:
            if schema:
                cursor.execute("""
                    SELECT owner, table_name, 'TABLE' as object_type 
                    FROM all_tables WHERE owner = UPPER(:schema)
                    UNION ALL
                    SELECT owner, view_name, 'VIEW' 
                    FROM all_views WHERE owner = UPPER(:schema)
                    ORDER BY 1, 2
                """, {"schema": schema})
            else:
                cursor.execute("""
                    SELECT owner, table_name, 'TABLE' as object_type 
                    FROM user_tables
                    UNION ALL
                    SELECT user, view_name, 'VIEW' 
                    FROM user_views
                    ORDER BY 1, 2
                """)
            
            rows = cursor.fetchall()
            return [
                {"schema": row[0], "table_name": row[1], "type": row[2]}
                for row in rows
            ]


@mcp.tool()
async def describe_table(
    table_name: str,
    schema: str = "",
    ctx: Context[ServerSession, AppContext] = None
) -> dict[str, Any]:
    """
    Get the structure/schema of a specific table.
    
    Args:
        table_name: Name of the table to describe
        schema: Optional schema name (default: current user)
        
    Returns:
        Table structure with column names, types, and constraints
    """
    pool = ctx.request_context.lifespan_context.pool
    
    with pool.acquire() as conn:
        with conn.cursor() as cursor:
            # Get column information
            if schema:
                cursor.execute("""
                    SELECT column_name, data_type, data_length, data_precision, 
                           data_scale, nullable, column_id
                    FROM all_tab_columns 
                    WHERE table_name = UPPER(:table_name) AND owner = UPPER(:schema)
                    ORDER BY column_id
                """, {"table_name": table_name, "schema": schema})
            else:
                cursor.execute("""
                    SELECT column_name, data_type, data_length, data_precision, 
                           data_scale, nullable, column_id
                    FROM user_tab_columns 
                    WHERE table_name = UPPER(:table_name)
                    ORDER BY column_id
                """, {"table_name": table_name})
            
            columns = []
            for row in cursor.fetchall():
                col_type = row[1]
                if row[3]:  # has precision
                    if row[4]:  # has scale
                        col_type = f"{row[1]}({row[3]},{row[4]})"
                    else:
                        col_type = f"{row[1]}({row[3]})"
                elif row[2] and row[1] in ('VARCHAR2', 'CHAR', 'NVARCHAR2'):
                    col_type = f"{row[1]}({row[2]})"
                    
                columns.append({
                    "name": row[0],
                    "type": col_type,
                    "nullable": row[5] == 'Y',
                    "position": row[6]
                })
            
            return {
                "table_name": table_name.upper(),
                "schema": schema.upper() if schema else DB_USER,
                "column_count": len(columns),
                "columns": columns
            }


@mcp.tool()
async def get_table_sample(
    table_name: str,
    limit: int = 10,
    schema: str = "",
    ctx: Context[ServerSession, AppContext] = None
) -> dict[str, Any]:
    """
    Get a sample of rows from a table.
    
    Args:
        table_name: Name of the table to sample
        limit: Maximum number of rows to return (default: 10, max: 100)
        schema: Optional schema name
        
    Returns:
        Sample rows from the table with column names
    """
    pool = ctx.request_context.lifespan_context.pool
    limit = min(limit, 100)  # Cap at 100 rows
    
    qualified_name = f"{schema}.{table_name}" if schema else table_name
    
    with pool.acquire() as conn:
        with conn.cursor() as cursor:
            cursor.execute(f"""
                SELECT * FROM {qualified_name} 
                FETCH FIRST :limit ROWS ONLY
            """, {"limit": limit})
            
            columns = [col[0] for col in cursor.description]
            rows = cursor.fetchall()
            
            return {
                "table_name": table_name.upper(),
                "schema": schema.upper() if schema else DB_USER,
                "columns": columns,
                "row_count": len(rows),
                "rows": [list(row) for row in rows]
            }


@mcp.tool()
async def get_table_count(
    table_name: str,
    schema: str = "",
    where_clause: str = "",
    ctx: Context[ServerSession, AppContext] = None
) -> dict[str, Any]:
    """
    Get the row count of a table with optional filtering.
    
    Args:
        table_name: Name of the table
        schema: Optional schema name
        where_clause: Optional WHERE clause for filtering (without the WHERE keyword)
        
    Returns:
        Row count of the table
    """
    pool = ctx.request_context.lifespan_context.pool
    
    qualified_name = f"{schema}.{table_name}" if schema else table_name
    
    with pool.acquire() as conn:
        with conn.cursor() as cursor:
            sql = f"SELECT COUNT(*) FROM {qualified_name}"
            if where_clause:
                sql += f" WHERE {where_clause}"
            
            cursor.execute(sql)
            count = cursor.fetchone()[0]
            
            return {
                "table_name": table_name.upper(),
                "schema": schema.upper() if schema else DB_USER,
                "count": count,
                "where_clause": where_clause or None
            }


@mcp.resource("schema://info")
def get_connection_info() -> str:
    """Get information about the database connection."""
    return f"""
ETE MOM Oracle Database Connection
===================================
DSN: {DB_DSN}
User: {DB_USER}

Available Tools:
- execute_query: Run any SQL query
- list_tables: List tables in a schema
- describe_table: Get table structure
- get_table_sample: Get sample rows
- get_table_count: Count rows in a table

Use the list_tables tool to see available tables.
"""


@mcp.resource("schema://help")
def get_help() -> str:
    """Get help on using this MCP server."""
    return """
SQL MOM ETE - Help
==================

This MCP server provides database access to the ETE MOM Oracle database.

Example queries:
- SELECT COUNT(*) FROM SEC_USER
- SELECT username, account_status FROM DBA_USERS WHERE account_status = 'OPEN'
- SELECT table_name FROM user_tables

Tips:
- Use describe_table to understand table structure before querying
- Use get_table_sample to preview data
- Use get_table_count for row counts
- For large result sets, add FETCH FIRST n ROWS ONLY
"""


@mcp.prompt(title="SQL Query Helper")
def sql_query_prompt(table_name: str, operation: str = "SELECT") -> str:
    """Generate a prompt for writing SQL queries."""
    return f"""
Help me write a {operation} query for the table '{table_name}'.

Please consider:
1. The table structure and column types
2. Best practices for {operation} operations
3. Performance implications
4. Any necessary WHERE clauses or joins

First, describe the table structure, then provide the query.
"""


@mcp.prompt(title="Data Analysis")
def data_analysis_prompt(tables: str) -> str:
    """Generate a prompt for analyzing data across tables."""
    return f"""
I need to analyze data from the following tables: {tables}

Please help me:
1. Understand the relationships between these tables
2. Write queries to extract meaningful insights
3. Identify any data quality issues
4. Suggest aggregations and metrics

Start by exploring the table structures and sample data.
"""


if __name__ == "__main__":
    # Run with stdio transport (default for MCP)
    mcp.run()
