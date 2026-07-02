# SQL MOM ETE

A Model Context Protocol (MCP) server for accessing the ETE MOM Oracle database, enabling LLMs to execute SQL queries, explore schemas, and interact with data.

## Quick Setup

1. **Create a `.env` file** with your Oracle credentials:
   ```bash
   cp .env.example .env
   # Edit .env and add your ORACLE_PASSWORD
   ```

2. **Test the server**:
   ```bash
   uv run mcp dev server.py
   ```

3. **Use in VS Code**: The `.vscode/mcp.json` is already configured. When you start the MCP server, you'll be prompted for the password.

## Features

### Tools
- **execute_query** - Execute any SQL query (SELECT, INSERT, UPDATE, DELETE)
- **list_tables** - List all tables in the database or a specific schema
- **describe_table** - Get the structure/schema of a specific table
- **get_table_sample** - Get sample rows from a table (up to 100)
- **get_table_count** - Get row count with optional WHERE filtering

### Resources
- `schema://info` - Connection information
- `schema://help` - Usage help and examples

### Prompts
- **SQL Query Helper** - Assists with writing SQL queries
- **Data Analysis** - Helps analyze data across tables

## Installation

```bash
# Clone or navigate to the project
cd sql-mom-ete

# Install dependencies (using uv)
uv sync
```

## Usage

### Run the server
```bash
uv run server.py
```

### Development mode (with MCP Inspector)
```bash
uv run mcp dev server.py
```

### Debug in VS Code
1. Open this folder in VS Code
2. The `.vscode/mcp.json` configuration is already set up
3. Use the MCP debugging features in VS Code

## Configuration

Edit `server.py` to configure your database connection:

1. Update the `db_config` in the `app_lifespan` function
2. Add your database driver:
   ```bash
   uv add oracledb    # For Oracle
   uv add psycopg2    # For PostgreSQL
   uv add pymysql     # For MySQL
   ```
3. Implement the actual database queries in each tool function

## Project Structure

```
sql-mom-ete/
├── .github/
│   └── copilot-instructions.md  # AI assistant guidelines
├── .vscode/
│   └── mcp.json                 # VS Code MCP configuration
├── server.py                    # Main MCP server
├── pyproject.toml               # Python project configuration
└── README.md                    # This file
```

## Documentation

- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [MCP Protocol Documentation](https://modelcontextprotocol.io)
- [MCP Specification](https://modelcontextprotocol.io/specification/latest)

## License

MIT
