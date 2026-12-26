"""
SQL Runner Module for Zippto Night Owl Analysis
===============================================
Execute SQL scripts against DuckDB and return results.
SQL is the primary analytical engine.

Author: Data Analytics Team
"""

import duckdb
import pandas as pd
import logging
from pathlib import Path
from typing import Union, Optional, List, Dict
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SQLRunner:
    """
    Handles execution of SQL scripts and queries against DuckDB.
    """
    
    def __init__(self, 
                 db_path: str = "data/processed/zippto.duckdb",
                 output_dir: str = "data/outputs"):
        """
        Initialize SQLRunner with configurable paths.
        
        Args:
            db_path: Path to DuckDB database file
            output_dir: Directory for saving query outputs
        """
        self.db_path = Path(db_path)
        self.output_dir = Path(output_dir)
        
        # Ensure output directory exists
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Verify database exists
        if not self.db_path.exists():
            raise FileNotFoundError(
                f"Database not found: {self.db_path}\n"
                f"Please run load_data.py first to create the database."
            )
        
        logger.info(f"SQLRunner initialized")
        logger.info(f"Database path: {self.db_path.absolute()}")
        logger.info(f"Output directory: {self.output_dir.absolute()}")
    
    def create_connection(self, read_only: bool = True):
        """
        Create and return DuckDB connection.
        
        Args:
            read_only: If True, opens connection in read-only mode
        """
        try:
            conn = duckdb.connect(str(self.db_path), read_only=read_only)
            logger.debug(f"Connected to database (read_only={read_only})")
            return conn
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            raise
    
    def execute_query(self, 
                     query: str, 
                     params: Optional[List] = None,
                     return_df: bool = True):
        """
        Execute a single SQL query.
        
        Args:
            query: SQL query string
            params: Optional parameters for parameterized queries
            return_df: If True, return pandas DataFrame, else DuckDB result
            
        Returns:
            Query results as DataFrame or DuckDB result object
        """
        conn = self.create_connection(read_only=True)
        
        try:
            logger.debug(f"Executing query: {query[:100]}...")
            
            if params:
                result = conn.execute(query, params)
            else:
                result = conn.execute(query)
            
            if return_df:
                df = result.df()
                logger.info(f"Query returned {len(df)} rows")
                return df
            else:
                return result
                
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            logger.error(f"Query: {query}")
            raise
        finally:
            conn.close()
    
    def execute_script(self, 
                      script_path: Union[str, Path],
                      save_results: bool = False) -> Dict[str, pd.DataFrame]:
        """
        Execute a SQL script file containing multiple statements.
        
        Args:
            script_path: Path to SQL script file
            save_results: If True, save SELECT query results to CSV
            
        Returns:
            Dictionary of {statement_index: result_dataframe} for SELECT queries
        """
        script_path = Path(script_path)
        
        if not script_path.exists():
            raise FileNotFoundError(f"SQL script not found: {script_path}")
        
        logger.info(f"Executing SQL script: {script_path.name}")
        
        # Read script content
        with open(script_path, 'r', encoding='utf-8') as f:
            sql_content = f.read()
        
        # Remove comments and split by semicolon
        statements = self._parse_sql_statements(sql_content)
        logger.info(f"Found {len(statements)} SQL statement(s)")
        
        conn = self.create_connection(read_only=False)
        results = {}
        
        try:
            for idx, stmt in enumerate(statements, 1):
                stmt = stmt.strip()
                if not stmt:
                    continue
                
                logger.debug(f"[Statement {idx}] {stmt[:80]}...")
                
                try:
                    result = conn.execute(stmt)
                    
                    # If it's a SELECT statement, fetch results
                    if stmt.upper().lstrip().startswith('SELECT'):
                        df = result.df()
                        results[f"statement_{idx}"] = df
                        logger.info(f"  → Returned {len(df)} rows")
                        
                        # Optionally save results
                        if save_results:
                            output_file = self.output_dir / f"{script_path.stem}_result_{idx}.csv"
                            df.to_csv(output_file, index=False)
                            logger.info(f"  → Saved to {output_file.name}")
                    else:
                        logger.info(f"  → Statement executed successfully")
                        
                except Exception as e:
                    logger.error(f"  ✗ Statement {idx} failed: {e}")
                    logger.error(f"  Statement: {stmt[:200]}")
                    # Continue with next statement
                    continue
            
            logger.info(f"✓ Script execution completed: {script_path.name}")
            return results
            
        finally:
            conn.close()
    
    def _parse_sql_statements(self, sql_content: str) -> List[str]:
        """
        Parse SQL content into individual statements.
        Handles comments and statement separation.
        
        Args:
            sql_content: Raw SQL content
            
        Returns:
            List of SQL statements
        """
        # Remove single-line comments
        lines = []
        for line in sql_content.split('\n'):
            # Remove everything after --
            if '--' in line:
                line = line[:line.index('--')]
            lines.append(line)
        
        sql_content = '\n'.join(lines)
        
        # Split by semicolon
        statements = [s.strip() for s in sql_content.split(';') if s.strip()]
        
        return statements
    
    def save_query_result(self, 
                         query: str,
                         output_file: str,
                         format: str = 'csv') -> str:
        """
        Execute query and save results to file.
        
        Args:
            query: SQL query
            output_file: Output filename (without extension)
            format: Output format ('csv', 'parquet', 'json')
            
        Returns:
            Path to saved file
        """
        df = self.execute_query(query)
        
        # Determine output path
        if format == 'csv':
            output_path = self.output_dir / f"{output_file}.csv"
            df.to_csv(output_path, index=False)
        elif format == 'parquet':
            output_path = self.output_dir / f"{output_file}.parquet"
            df.to_parquet(output_path, index=False)
        elif format == 'json':
            output_path = self.output_dir / f"{output_file}.json"
            df.to_json(output_path, orient='records', indent=2)
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        logger.info(f"Results saved to: {output_path}")
        return str(output_path)
    
    def get_table_info(self, table_name: str) -> pd.DataFrame:
        """
        Get column information for a table.
        
        Args:
            table_name: Name of table
            
        Returns:
            DataFrame with column information
        """
        query = f"DESCRIBE {table_name};"
        return self.execute_query(query)
    
    def get_table_sample(self, 
                        table_name: str, 
                        n: int = 10) -> pd.DataFrame:
        """
        Get sample rows from a table.
        
        Args:
            table_name: Name of table
            n: Number of rows to sample
            
        Returns:
            DataFrame with sample rows
        """
        query = f"SELECT * FROM {table_name} LIMIT {n};"
        return self.execute_query(query)
    
    def run_data_quality_checks(self) -> pd.DataFrame:
        """
        Run comprehensive data quality checks.
        
        Returns:
            DataFrame with data quality results
        """
        logger.info("Running data quality checks...")
        
        checks = []
        
        # Check 1: Row counts
        df = self.execute_query("SELECT * FROM vw_data_validation")
        checks.append(("Row Count Validation", df))
        
        # Check 2: Null values in critical columns
        null_check_query = """
        SELECT 
            'orders' as table_name,
            COUNT(*) as total_rows,
            SUM(CASE WHEN order_id IS NULL THEN 1 ELSE 0 END) as null_order_id,
            SUM(CASE WHEN customer_id IS NULL THEN 1 ELSE 0 END) as null_customer_id,
            SUM(CASE WHEN created_at IS NULL THEN 1 ELSE 0 END) as null_created_at
        FROM orders
        UNION ALL
        SELECT 
            'customers',
            COUNT(*),
            SUM(CASE WHEN customer_id IS NULL THEN 1 ELSE 0 END),
            0,
            0
        FROM customers;
        """
        df = self.execute_query(null_check_query)
        checks.append(("Null Value Check", df))
        
        return checks


def main():
    """Main entry point for SQL runner."""
    runner = SQLRunner()
    
    # Example: Get table information
    print("\n=== ORDERS TABLE INFO ===")
    print(runner.get_table_info('orders'))
    
    # Example: Get sample data
    print("\n=== ORDERS SAMPLE (5 rows) ===")
    print(runner.get_table_sample('orders', n=5))
    
    # Example: Run validation
    print("\n=== DATA VALIDATION ===")
    result = runner.execute_query("SELECT * FROM vw_data_validation")
    print(result)


if __name__ == "__main__":
    main()
