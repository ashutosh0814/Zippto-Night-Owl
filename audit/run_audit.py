"""
Zippto Night Owl Project - Independent Senior Analytics Audit
Execute comprehensive validation of all project claims and calculations.
"""

import duckdb
import pandas as pd
from pathlib import Path
from datetime import datetime

class ProjectAuditor:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.conn = duckdb.connect(db_path)
        self.audit_results = []
        self.failures = []
        
    def execute_audit_sql(self):
        """Execute the comprehensive audit SQL script"""
        audit_sql_path = Path(__file__).parent / "audit_script.sql"
        with open(audit_sql_path, 'r', encoding='utf-8') as f:
            audit_sql = f.read()
        
        print("Executing comprehensive audit SQL...")
        self.conn.execute(audit_sql)
        print("✓ Audit views created\n")
    
    def run_audit_check(self, check_name: str, query: str, description: str):
        """Run a single audit check and record results"""
        print(f"Checking: {description}...")
        try:
            result = self.conn.execute(query).fetchdf()
            self.audit_results.append({
                'check_name': check_name,
                'description': description,
                'status': 'EXECUTED',
                'result': result
            })
            return result
        except Exception as e:
            self.audit_results.append({
                'check_name': check_name,
                'description': description,
                'status': 'ERROR',
                'error': str(e)
            })
            self.failures.append({
                'check': check_name,
                'error': str(e)
            })
            print(f"  ✗ ERROR: {str(e)}")
            return None
    
    def generate_audit_report(self):
        """Generate comprehensive audit report"""
        
        report = []
        report.append("=" * 80)
        report.append("ZIPPTO NIGHT OWL PROJECT - INDEPENDENT SENIOR ANALYTICS AUDIT")
        report.append("=" * 80)
        report.append(f"Audit Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"Database: {self.db_path}")
        report.append("")
        
        # Section 1: Raw Data Verification
        report.append("SECTION 1: RAW DATA VERIFICATION")
        report.append("-" * 80)
        
        result = self.run_audit_check(
            "raw_counts",
            "SELECT * FROM audit_raw_counts ORDER BY table_name",
            "Raw table row counts"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
            
            # Check for failures
            failures = result[result['status'] == 'FAIL']
            if len(failures) > 0:
                for _, row in failures.iterrows():
                    self.failures.append({
                        'check': f"Raw count - {row['table_name']}",
                        'expected': row['claimed_count'],
                        'actual': row['actual_count']
                    })
        
        result = self.run_audit_check(
            "duplicate_ids",
            "SELECT * FROM audit_duplicate_order_ids",
            "Duplicate order IDs"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
            
            if result['status'].iloc[0] == 'FAIL':
                self.failures.append({
                    'check': 'Duplicate order IDs',
                    'expected': result['claimed_duplicate_count'].iloc[0],
                    'actual': result['duplicate_id_count'].iloc[0]
                })
        
        result = self.run_audit_check(
            "exact_duplicates",
            "SELECT * FROM audit_exact_duplicates",
            "Exact duplicate rows (all columns)"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
        
        result = self.run_audit_check(
            "utc_timestamps",
            "SELECT * FROM audit_utc_timestamps",
            "UTC timestamp identification"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
            
            if result['status'].iloc[0] == 'FAIL':
                self.failures.append({
                    'check': 'UTC timestamps',
                    'expected': result['claimed_count'].iloc[0],
                    'actual': result['utc_timestamp_count'].iloc[0]
                })
        
        result = self.run_audit_check(
            "city_variations",
            "SELECT * FROM audit_city_variations",
            "City name variations in raw data"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
        
        result = self.run_audit_check(
            "test_orders",
            "SELECT * FROM audit_test_orders",
            "Test orders identification"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
            
            if result['status'].iloc[0] == 'FAIL':
                self.failures.append({
                    'check': 'Test orders',
                    'expected': result['claimed_count'].iloc[0],
                    'actual': result['test_order_count'].iloc[0]
                })
        
        result = self.run_audit_check(
            "refund_linkage",
            "SELECT * FROM audit_refund_linkage",
            "Refund linkage to orders"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
            
            if result['status'].iloc[0] == 'FAIL':
                self.failures.append({
                    'check': 'Refund count',
                    'expected': result['claimed_total_refunds'].iloc[0],
                    'actual': result['total_refunds'].iloc[0]
                })
        
        result = self.run_audit_check(
            "cancellations",
            "SELECT * FROM audit_cancellations",
            "Cancelled orders count"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
            
            if result['status'].iloc[0] == 'FAIL':
                self.failures.append({
                    'check': 'Cancellations',
                    'expected': result['claimed_count'].iloc[0],
                    'actual': result['cancelled_order_count'].iloc[0]
                })
        
        # Section 2: Cleaned Data Verification
        report.append("")
        report.append("SECTION 2: CLEANED DATA VERIFICATION")
        report.append("-" * 80)
        
        result = self.run_audit_check(
            "cleaned_orders",
            "SELECT * FROM audit_cleaned_orders",
            "Cleaned delivered orders count"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
            
            if result['status'].iloc[0] == 'FAIL':
                self.failures.append({
                    'check': 'Cleaned orders count',
                    'expected': result['claimed_count'].iloc[0],
                    'actual': result['cleaned_order_count'].iloc[0]
                })
        
        result = self.run_audit_check(
            "cleaned_duplicates",
            "SELECT * FROM audit_cleaned_duplicates",
            "No duplicates in cleaned data"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
            
            if result['status'].iloc[0] == 'FAIL':
                self.failures.append({
                    'check': 'Cleaned data duplicates',
                    'issue': f"{result['remaining_duplicates'].iloc[0]} duplicates remain"
                })
        
        result = self.run_audit_check(
            "cleaned_test_orders",
            "SELECT * FROM audit_cleaned_test_orders",
            "No test orders in cleaned data"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
            
            if result['status'].iloc[0] == 'FAIL':
                self.failures.append({
                    'check': 'Test orders in cleaned data',
                    'issue': f"{result['test_orders_remaining'].iloc[0]} test orders remain"
                })
        
        result = self.run_audit_check(
            "cleaned_status",
            "SELECT * FROM audit_cleaned_status",
            "Order status distribution in cleaned data"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
        
        result = self.run_audit_check(
            "cleaned_cities",
            "SELECT * FROM audit_cleaned_cities",
            "City standardization in cleaned data"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
        
        # Section 3: Boundary Conditions
        report.append("")
        report.append("SECTION 3: BOUNDARY CONDITION TESTS")
        report.append("-" * 80)
        
        result = self.run_audit_check(
            "time_boundaries",
            "SELECT * FROM audit_time_boundaries",
            "Time boundary classifications (23:59, 00:00, 03:59, 04:00)"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
            
            failures = result[result['status'] == 'FAIL']
            if len(failures) > 0:
                for _, row in failures.iterrows():
                    self.failures.append({
                        'check': f"Time boundary {row['test_time']}",
                        'expected': row['expected_classification'],
                        'actual': row['actual_classification']
                    })
        
        result = self.run_audit_check(
            "launch_date",
            "SELECT * FROM audit_launch_date",
            "Launch date boundary (2026-09-28 00:00 IST)"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
            
            if result['status'].iloc[0] == 'FAIL':
                self.failures.append({
                    'check': 'Launch date boundary',
                    'expected': '2026-09-28 00:00:00',
                    'actual': result['first_order'].iloc[0]
                })
        
        result = self.run_audit_check(
            "night_classification",
            "SELECT * FROM audit_night_classification",
            "Night classification hour ranges"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
            
            # Verify night is 0-3, day is 4-23
            for _, row in result.iterrows():
                if row['is_night']:
                    if row['min_hour'] < 0 or row['max_hour'] > 3:
                        self.failures.append({
                            'check': 'Night hour range',
                            'expected': '0-3',
                            'actual': f"{row['min_hour']}-{row['max_hour']}"
                        })
                else:
                    if row['min_hour'] < 4 or row['max_hour'] > 23:
                        self.failures.append({
                            'check': 'Day hour range',
                            'expected': '4-23',
                            'actual': f"{row['min_hour']}-{row['max_hour']}"
                        })
        
        # Section 4: Unit Economics
        report.append("")
        report.append("SECTION 4: UNIT ECONOMICS VERIFICATION")
        report.append("-" * 80)
        
        result = self.run_audit_check(
            "gross_margin",
            "SELECT * FROM audit_gross_margin",
            "Gross margin revenue calculation"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
            
            if result['status'].iloc[0] == 'FAIL':
                self.failures.append({
                    'check': 'Gross margin calculation',
                    'issue': f"Max difference: {result['max_difference'].iloc[0]}"
                })
        
        result = self.run_audit_check(
            "rider_costs",
            "SELECT * FROM audit_rider_costs ORDER BY hour_of_day",
            "Rider cost by hour"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
        
        result = self.run_audit_check(
            "packaging_costs",
            "SELECT * FROM audit_packaging_costs",
            "Packaging cost verification"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
            
            if result['status'].iloc[0] == 'FAIL':
                self.failures.append({
                    'check': 'Packaging cost',
                    'expected': 7.00,
                    'actual': result['avg_packaging_cost'].iloc[0]
                })
        
        result = self.run_audit_check(
            "night_store_costs",
            "SELECT * FROM audit_night_store_costs",
            "Night store cost allocation"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
        
        result = self.run_audit_check(
            "zero_order_nights",
            "SELECT * FROM audit_zero_order_nights",
            "Zero-order store-nights"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
        
        result = self.run_audit_check(
            "contribution_margin",
            "SELECT * FROM audit_contribution_margin",
            "Contribution margin calculation"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
            
            if result['status'].iloc[0] == 'FAIL':
                self.failures.append({
                    'check': 'Contribution margin calculation',
                    'issue': f"Max difference: {result['max_difference'].iloc[0]}"
                })
        
        result = self.run_audit_check(
            "contribution_by_period",
            "SELECT * FROM audit_contribution_by_period",
            "Overall contribution margin by time period"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
        
        # Section 5: Business Questions
        report.append("")
        report.append("SECTION 5: BUSINESS QUESTIONS RE-EXECUTION")
        report.append("-" * 80)
        
        questions = [
            ("q1_total_orders", "SELECT * FROM audit_q1_total_orders", "Q1: Total cleaned delivered orders"),
            ("q2_net_gmv", "SELECT * FROM audit_q2_net_gmv_by_city", "Q2: Net GMV by city"),
            ("q3_night_percentage", "SELECT * FROM audit_q3_night_percentage", "Q3: Night order percentage"),
            ("q4_avg_gmv", "SELECT * FROM audit_q4_avg_gmv", "Q4: Average GMV by time period"),
            ("q5_ontime", "SELECT * FROM audit_q5_ontime_delivery", "Q5: On-time delivery percentage"),
            ("q6_contribution", "SELECT * FROM audit_q6_avg_contribution", "Q6: Average contribution margin by period"),
            ("q7_worst_city", "SELECT * FROM audit_q7_worst_night_city", "Q7: Worst performing night city"),
            ("q8_repeat_rate", "SELECT * FROM audit_q8_repeat_rate", "Q8: Repeat customer rate"),
            ("q9_refund_rate", "SELECT * FROM audit_q9_refund_rate", "Q9: Refund rate"),
            ("q10_duplicates", "SELECT * FROM audit_q10_duplicates", "Q10: Duplicate IDs (reference check)"),
            ("q11_utc", "SELECT * FROM audit_q11_utc_timestamps", "Q11: UTC timestamps (reference check)"),
            ("q12_experiment", "SELECT * FROM audit_q12_experiment_lift", "Q12: Experiment lift")
        ]
        
        for check_name, query, description in questions:
            result = self.run_audit_check(check_name, query, description)
            if result is not None:
                report.append(result.to_string(index=False))
                report.append("")
        
        # Section 6: Experiment Verification
        report.append("")
        report.append("SECTION 6: EXPERIMENT VERIFICATION")
        report.append("-" * 80)
        
        result = self.run_audit_check(
            "experiment_users",
            "SELECT * FROM audit_experiment_users",
            "All 42,000 users included"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
            
            if result['status'].iloc[0] == 'FAIL':
                self.failures.append({
                    'check': 'Experiment user count',
                    'expected': 42000,
                    'actual': result['total_users'].iloc[0]
                })
        
        result = self.run_audit_check(
            "experiment_groups",
            "SELECT * FROM audit_experiment_groups",
            "Group assignment split"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
        
        result = self.run_audit_check(
            "experiment_balance_age",
            "SELECT * FROM audit_experiment_balance_age",
            "Baseline balance - Age"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
        
        result = self.run_audit_check(
            "experiment_balance_city",
            "SELECT * FROM audit_experiment_balance_city",
            "Baseline balance - City distribution"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
        
        result = self.run_audit_check(
            "experiment_uniqueness",
            "SELECT * FROM audit_experiment_user_uniqueness",
            "User-level aggregation (no duplicate users)"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
            
            if result['status'].iloc[0] == 'FAIL':
                self.failures.append({
                    'check': 'Experiment user uniqueness',
                    'issue': f"Duplicate users found"
                })
        
        result = self.run_audit_check(
            "experiment_zero_orders",
            "SELECT * FROM audit_experiment_zero_order_users",
            "Zero-order users included"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
        
        result = self.run_audit_check(
            "experiment_night_orders",
            "SELECT * FROM audit_experiment_night_orders",
            "Night orders treatment effect"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
        
        result = self.run_audit_check(
            "experiment_contribution",
            "SELECT * FROM audit_experiment_contribution",
            "Contribution margin treatment effect"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
        
        # Section 7: Master Summary
        report.append("")
        report.append("SECTION 7: MASTER AUDIT SUMMARY")
        report.append("=" * 80)
        
        result = self.run_audit_check(
            "master_summary",
            "SELECT * FROM audit_master_summary",
            "All critical checks"
        )
        if result is not None:
            report.append(result.to_string(index=False))
            report.append("")
        
        # Final Summary
        report.append("")
        report.append("=" * 80)
        report.append("AUDIT RESULTS SUMMARY")
        report.append("=" * 80)
        
        total_checks = len(self.audit_results)
        passed_checks = sum(1 for r in self.audit_results if r['status'] == 'EXECUTED')
        failed_checks = len(self.failures)
        
        report.append(f"Total checks executed: {total_checks}")
        report.append(f"Checks executed successfully: {passed_checks}")
        report.append(f"Critical failures detected: {failed_checks}")
        report.append("")
        
        if failed_checks > 0:
            report.append("CRITICAL FAILURES DETECTED:")
            report.append("-" * 80)
            for i, failure in enumerate(self.failures, 1):
                report.append(f"\n{i}. {failure.get('check', 'Unknown check')}")
                for key, value in failure.items():
                    if key != 'check':
                        report.append(f"   {key}: {value}")
            report.append("")
            report.append("OVERALL AUDIT STATUS: ❌ FAIL")
        else:
            report.append("OVERALL AUDIT STATUS: ✅ PASS")
        
        report.append("=" * 80)
        
        return "\n".join(report)
    
    def save_report(self, report: str):
        """Save audit report to file"""
        output_path = Path(__file__).parent / "AUDIT_REPORT.txt"
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"\n✓ Audit report saved to: {output_path}")
        
        # Also save failures to CSV if any
        if self.failures:
            failures_df = pd.DataFrame(self.failures)
            failures_path = Path(__file__).parent / "AUDIT_FAILURES.csv"
            failures_df.to_csv(failures_path, index=False)
            print(f"✓ Failures summary saved to: {failures_path}")
    
    def close(self):
        """Close database connection"""
        self.conn.close()


def main():
    """Execute complete project audit"""
    
    print("=" * 80)
    print("ZIPPTO NIGHT OWL PROJECT - INDEPENDENT SENIOR ANALYTICS AUDIT")
    print("=" * 80)
    print()
    
    # Database path
    db_path = Path(__file__).parent.parent / "data" / "processed" / "zippto.duckdb"
    
    if not db_path.exists():
        print(f"ERROR: Database not found at {db_path}")
        return
    
    print(f"Database: {db_path}")
    print()
    
    # Initialize auditor
    auditor = ProjectAuditor(str(db_path))
    
    try:
        # Execute audit SQL
        auditor.execute_audit_sql()
        
        # Generate comprehensive report
        report = auditor.generate_audit_report()
        
        # Print report to console
        print("\n" + report)
        
        # Save report to file
        auditor.save_report(report)
        
        # Return exit code based on failures
        if auditor.failures:
            print("\n⚠️  AUDIT FAILED - Critical issues detected")
            return 1
        else:
            print("\n✅ AUDIT PASSED - All checks successful")
            return 0
            
    finally:
        auditor.close()


if __name__ == "__main__":
    exit(main())
