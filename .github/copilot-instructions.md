# SQL MOM ETE - Copilot Instructions

This is a Model Context Protocol (MCP) server for database access, built with the Python MCP SDK.

## Project Overview

- **Purpose**: Provide database access tools for LLMs through the MCP protocol
- **Language**: Python 3.10+
- **Framework**: FastMCP (from the MCP Python SDK)

## SDK Documentation

- **MCP Python SDK**: https://github.com/modelcontextprotocol/python-sdk
- **API Reference**: https://modelcontextprotocol.github.io/python-sdk/api/
- **MCP Specification**: https://modelcontextprotocol.io/specification/latest
- **Protocol Documentation**: https://modelcontextprotocol.io

## Key Concepts

### Tools
Tools let LLMs take actions through the server. In this project, tools are used for:
- Executing SQL queries
- Listing database tables
- Describing table schemas
- Sampling data

### Resources
Resources expose data to LLMs. This server exposes:
- `schema://tables` - List of all tables
- `schema://table/{table_name}` - Schema for specific tables

### Prompts
Reusable templates for LLM interactions:
- SQL Query Helper - Assists with writing SQL queries
- Data Analysis - Helps analyze data across tables

## Development Commands

```bash
# Run the server
uv run server.py

# Development mode with MCP Inspector
uv run mcp dev server.py

# Add dependencies
uv add <package-name>
```

## Adding Database Support

To add actual database connectivity:

1. Add the database driver:
   ```bash
   uv add oracledb  # For Oracle
   uv add psycopg2  # For PostgreSQL
   uv add pymysql   # For MySQL
   ```

2. Configure the connection in `server.py`:
   - Update the `AppContext` dataclass
   - Implement connection pooling in `app_lifespan`
   - Update the tool implementations

## Code Style

- Use type hints for all function parameters and returns
- Document tools with clear docstrings (these become tool descriptions)
- Use `Context` parameter for accessing server capabilities
- Follow PEP 8 style guidelines

## Testing

Test the server using the MCP Inspector:
```bash
uv run mcp dev server.py
```

Then open the inspector UI to test tools and resources.
