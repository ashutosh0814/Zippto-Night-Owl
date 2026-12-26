"""
Data Loading Module for Zippto Night Owl Analysis
==================================================
Loads raw CSV and JSON data into DuckDB database.
SQL is the primary analytical engine.

Author: Data Analytics Team
"""

import duckdb
import pandas as pd
import json
import logging
from pathlib import Path
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DataLoader:
    """
    Handles loading of raw data files into DuckDB database.
    """
    
    def __init__(self, 
                 db_path: str = "data/processed/zippto.duckdb",
                 raw_data_dir: str = "data/raw",
                 sql_dir: str = "sql"):
        """
        Initialize DataLoader with configurable paths.
        
        Args:
            db_path: Path to DuckDB database file
            raw_data_dir: Directory containing raw data files
            sql_dir: Directory containing SQL scripts
        """
        self.db_path = Path(db_path)
        self.raw_data_dir = Path(raw_data_dir)
        self.sql_dir = Path(sql_dir)
        
        # Ensure directories exist
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Expected row counts for validation
        self.expected_counts = {
            'orders': 340249,
            'customers': 42000,
            'stores': 28,
            'riders': 240,
            'experiment_assignment': 42000,
            'cost_rider_by_hour': 24
        }
        
        logger.info(f"DataLoader initialized")
        logger.info(f"Database path: {self.db_path.absolute()}")
        logger.info(f"Raw data directory: {self.raw_data_dir.absolute()}")
    
    def create_connection(self):
        """Create and return DuckDB connection."""
        try:
            conn = duckdb.connect(str(self.db_path))
            logger.info(f"Connected to database: {self.db_path}")
            return conn
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            raise
    
    def execute_sql_script(self, conn, script_path: Path):
        """
        Execute a SQL script file.
        
        Args:
            conn: DuckDB connection
            script_path: Path to SQL script
        """
        try:
            logger.info(f"Executing SQL script: {script_path.name}")
            with open(script_path, 'r', encoding='utf-8') as f:
                sql_content = f.read()
            
            # Execute the script
            conn.execute(sql_content)
            logger.info(f"✓ Successfully executed: {script_path.name}")
            
        except Exception as e:
            logger.error(f"✗ Failed to execute {script_path.name}: {e}")
            raise
    
    def load_csv_to_table(self, conn, csv_file: str, table_name: str):
        """
        Load CSV file into DuckDB table.
        
        Args:
            conn: DuckDB connection
            csv_file: Name of CSV file (without path)
            table_name: Target table name
        """
        csv_path = self.raw_data_dir / csv_file
        
        if not csv_path.exists():
            logger.error(f"CSV file not found: {csv_path}")
            raise FileNotFoundError(f"CSV file not found: {csv_path}")
        
        try:
            logger.info(f"Loading {csv_file} into {table_name}...")
            
            # Use DuckDB's native CSV reader with proper handling
            # Read the CSV to check structure first
            df = pd.read_csv(csv_path)
            logger.info(f"  Detected {len(df)} rows and {len(df.columns)} columns")
            
            # Insert data using DuckDB
            conn.execute(f"INSERT INTO {table_name} SELECT * FROM df")
            
            # Verify row count
            actual_count = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
            logger.info(f"✓ Loaded {actual_count:,} rows into {table_name}")
            
            # Validate against expected count
            if table_name in self.expected_counts:
                expected = self.expected_counts[table_name]
                if actual_count == expected:
                    logger.info(f"  ✓ Row count validated: {actual_count:,} = {expected:,}")
                else:
                    logger.warning(f"  ⚠ Row count mismatch: {actual_count:,} != {expected:,}")
            
            return actual_count
            
        except Exception as e:
            logger.error(f"✗ Failed to load {csv_file}: {e}")
            raise
    
    def load_cost_sheet_json(self, conn):
        """
        Load cost_sheet.json into cost_sheet table.
        
        Args:
            conn: DuckDB connection
        """
        json_path = self.raw_data_dir / "cost_sheet.json"
        
        if not json_path.exists():
            logger.error(f"JSON file not found: {json_path}")
            raise FileNotFoundError(f"JSON file not found: {json_path}")
        
        try:
            logger.info(f"Loading cost_sheet.json...")
            
            with open(json_path, 'r') as f:
                cost_data = json.load(f)
            
            # Insert each key-value pair
            for key, value in cost_data.items():
                if key != 'notes':
                    conn.execute("""
                        INSERT INTO cost_sheet (parameter_name, parameter_value, notes)
                        VALUES (?, ?, ?)
                    """, [key, float(value), cost_data.get('notes', '')])
            
            # Also insert notes as a parameter
            if 'notes' in cost_data:
                conn.execute("""
                    INSERT INTO cost_sheet (parameter_name, parameter_value, notes)
                    VALUES ('notes', NULL, ?)
                """, [cost_data['notes']])
            
            row_count = conn.execute("SELECT COUNT(*) FROM cost_sheet").fetchone()[0]
            logger.info(f"✓ Loaded {row_count} parameters from cost_sheet.json")
            
            # Display the loaded parameters
            result = conn.execute("SELECT * FROM cost_sheet WHERE parameter_value IS NOT NULL").fetchdf()
            logger.info("  Cost parameters:")
            for _, row in result.iterrows():
                logger.info(f"    {row['parameter_name']}: {row['parameter_value']}")
            
        except Exception as e:
            logger.error(f"✗ Failed to load cost_sheet.json: {e}")
            raise
    
    def validate_primary_keys(self, conn):
        """
        Validate primary keys and check for duplicates.
        
        Args:
            conn: DuckDB connection
        """
        logger.info("Validating primary keys and checking for duplicates...")
        
        pk_checks = {
            'orders': 'order_id',
            'customers': 'customer_id',
            'stores': 'store_id',
            'riders': 'rider_id',
            'experiment_assignment': 'customer_id',
            'cost_rider_by_hour': 'hour'
        }
        
        has_warnings = False
        
        for table, pk_column in pk_checks.items():
            result = conn.execute(f"""
                SELECT 
                    COUNT(*) as total_rows,
                    COUNT(DISTINCT {pk_column}) as unique_keys,
                    COUNT(*) - COUNT(DISTINCT {pk_column}) as duplicates
                FROM {table}
            """).fetchone()
            
            total, unique, duplicates = result
            
            if duplicates == 0:
                logger.info(f"  ✓ {table}.{pk_column}: {unique:,} unique keys (no duplicates)")
            else:
                logger.warning(f"  ⚠ {table}.{pk_column}: {duplicates:,} duplicate row(s) found!")
                logger.warning(f"    Total: {total:,} | Unique: {unique:,} | Duplicates: {duplicates:,}")
                has_warnings = True
                
                # Show sample duplicates for orders
                if table == 'orders':
                    dupes = conn.execute(f"""
                        SELECT {pk_column}, COUNT(*) as dup_count
                        FROM {table}
                        GROUP BY {pk_column}
                        HAVING COUNT(*) > 1
                        ORDER BY dup_count DESC
                        LIMIT 3
                    """).fetchdf()
                    logger.warning(f"    Sample duplicates:\n{dupes.to_string()}")
        
        return not has_warnings
    
    def validate_relationships(self, conn):
        """
        Validate foreign key relationships.
        
        Args:
            conn: DuckDB connection
        """
        logger.info("Validating relationships...")
        
        checks = [
            {
                'name': 'orders → customers',
                'query': """
                    SELECT COUNT(*) as orphan_count
                    FROM orders o
                    LEFT JOIN customers c ON o.customer_id = c.customer_id
                    WHERE c.customer_id IS NULL
                """
            },
            {
                'name': 'orders → stores',
                'query': """
                    SELECT COUNT(*) as orphan_count
                    FROM orders o
                    LEFT JOIN stores s ON o.store_id = s.store_id
                    WHERE s.store_id IS NULL
                """
            },
            {
                'name': 'orders → riders',
                'query': """
                    SELECT COUNT(*) as orphan_count
                    FROM orders o
                    LEFT JOIN riders r ON o.rider_id = r.rider_id
                    WHERE r.rider_id IS NULL
                """
            },
            {
                'name': 'experiment_assignment → customers',
                'query': """
                    SELECT COUNT(*) as orphan_count
                    FROM experiment_assignment ea
                    LEFT JOIN customers c ON ea.customer_id = c.customer_id
                    WHERE c.customer_id IS NULL
                """
            }
        ]
        
        all_valid = True
        
        for check in checks:
            orphan_count = conn.execute(check['query']).fetchone()[0]
            
            if orphan_count == 0:
                logger.info(f"  ✓ {check['name']}: All foreign keys valid")
            else:
                logger.warning(f"  ⚠ {check['name']}: {orphan_count} orphan record(s)")
                all_valid = False
        
        return all_valid
    
    def print_summary(self, conn):
        """
        Print data loading summary.
        
        Args:
            conn: DuckDB connection
        """
        logger.info("=" * 70)
        logger.info("DATA LOADING SUMMARY")
        logger.info("=" * 70)
        
        # Row counts
        result = conn.execute("SELECT * FROM vw_data_validation ORDER BY table_name").fetchdf()
        logger.info("\nTable Row Counts:")
        logger.info("-" * 70)
        for _, row in result.iterrows():
            logger.info(f"  {row['table_name']:25} | "
                       f"Expected: {row['expected_rows']:>7,} | "
                       f"Actual: {row['actual_rows']:>7,} | "
                       f"{row['validation_status']}")
        
        logger.info("=" * 70)
    
    def load_all_data(self):
        """
        Main method to load all data files into DuckDB.
        """
        logger.info("=" * 70)
        logger.info("ZIPPTO NIGHT OWL - DATA LOADING PIPELINE")
        logger.info("=" * 70)
        logger.info(f"Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("")
        
        try:
            # Create database connection
            conn = self.create_connection()
            
            # Step 1: Create tables
            logger.info("\n[STEP 1] Creating table schemas...")
            self.execute_sql_script(conn, self.sql_dir / "00_create_tables.sql")
            
            # Step 2: Load CSV files
            logger.info("\n[STEP 2] Loading CSV files...")
            csv_mappings = [
                ('orders.csv', 'orders'),
                ('customers.csv', 'customers'),
                ('stores.csv', 'stores'),
                ('riders.csv', 'riders'),
                ('experiment_assignment.csv', 'experiment_assignment'),
                ('cost_rider_by_hour.csv', 'cost_rider_by_hour')
            ]
            
            for csv_file, table_name in csv_mappings:
                self.load_csv_to_table(conn, csv_file, table_name)
            
            # Step 3: Load JSON file
            logger.info("\n[STEP 3] Loading JSON configuration...")
            self.load_cost_sheet_json(conn)
            
            # Step 4: Validate primary keys
            logger.info("\n[STEP 4] Validating primary keys...")
            pk_valid = self.validate_primary_keys(conn)
            
            # Step 5: Validate relationships
            logger.info("\n[STEP 5] Validating foreign key relationships...")
            fk_valid = self.validate_relationships(conn)
            
            # Step 6: Print summary
            logger.info("\n[STEP 6] Generating summary report...")
            self.print_summary(conn)
            
            # Final status
            logger.info("\n" + "=" * 70)
            if pk_valid and fk_valid:
                logger.info("✓ DATA LOADING COMPLETED SUCCESSFULLY")
            else:
                logger.warning("⚠ DATA LOADING COMPLETED WITH WARNINGS")
            logger.info(f"End time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            logger.info("=" * 70)
            
            conn.close()
            return True
            
        except Exception as e:
            logger.error(f"\n✗ DATA LOADING FAILED: {e}")
            logger.error("=" * 70)
            raise


def main():
    """Main entry point for data loading."""
    loader = DataLoader()
    loader.load_all_data()


if __name__ == "__main__":
    main()
