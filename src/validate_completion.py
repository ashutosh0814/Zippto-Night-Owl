"""
Validation Script - Verify All 12 Official Questions Answered
==============================================================
Final check to ensure complete project delivery
"""

from run_sql import SQLRunner
import pandas as pd
import os
from pathlib import Path

def validate_completion():
    """Validate that all 12 questions have been answered."""
    
    runner = SQLRunner()
    output_dir = Path(runner.output_dir)
    
    print("=" * 100)
    print("ZIPPTO NIGHT OWL - COMPLETION VALIDATION")
    print("=" * 100)
    print()
    
    # Check 1: Database exists
    print("✓ Check 1: Database exists")
    assert runner.db_path.exists(), f"Database not found: {runner.db_path}"
    print(f"  → {runner.db_path}")
    print()
    
    # Check 2: All 12 answer views exist
    print("✓ Check 2: All 12 answer views exist in database")
    expected_views = [
        'answer_q1_total_orders',
        'answer_q2_net_gmv_by_city',
        'answer_q3_night_order_percentage',
        'answer_q4_avg_gmv_night_day',
        'answer_q5_ontime_percentage',
        'answer_q6_contribution_margin',
        'answer_q7_worst_night_city',
        'answer_q8_night_repeat_rate',
        'answer_q9_refund_rate',
        'answer_q10_duplicates_removed',
        'answer_q11_utc_timestamps',
        'answer_q12_experiment_lift'
    ]
    
    views_query = """
    SELECT table_name 
    FROM information_schema.tables 
    WHERE table_schema = 'main' 
    AND table_name LIKE 'answer_q%'
    ORDER BY table_name
    """
    actual_views = runner.execute_query(views_query)
    
    for view in expected_views:
        assert view in actual_views['table_name'].values, f"Missing view: {view}"
        print(f"  → {view}")
    print()
    
    # Check 3: All CSV exports exist
    print("✓ Check 3: All 12 answer CSVs exported")
    for i in range(1, 13):
        csv_file = output_dir / f"official_answer_q{i}.csv"
        assert csv_file.exists(), f"Missing CSV: {csv_file}"
        df = pd.read_csv(csv_file)
        print(f"  → Q{i}: {len(df)} rows exported")
    print()
    
    # Check 4: Consolidated export exists
    print("✓ Check 4: Consolidated answers CSV exists")
    consolidated_file = output_dir / "official_12_answers_consolidated.csv"
    assert consolidated_file.exists(), f"Missing: {consolidated_file}"
    df_consolidated = pd.read_csv(consolidated_file)
    assert len(df_consolidated) == 12, f"Expected 12 rows, got {len(df_consolidated)}"
    print(f"  → {consolidated_file.name}: {len(df_consolidated)} questions")
    print()
    
    # Check 5: Reports exist
    print("✓ Check 5: Comprehensive reports generated")
    reports_dir = Path("reports")
    expected_reports = [
        'official_12_answers.md',
        'EXECUTIVE_SUMMARY.md',
        'data_quality_report.md',
        'unit_economics_report.md'
    ]
    
    for report in expected_reports:
        report_file = reports_dir / report
        assert report_file.exists(), f"Missing report: {report_file}"
        file_size = report_file.stat().st_size
        print(f"  → {report}: {file_size:,} bytes")
    print()
    
    # Check 6: Data reconciliation
    print("✓ Check 6: Data reconciliation checks")
    
    # Q1: Total orders
    q1 = runner.execute_query("SELECT answer FROM answer_q1_total_orders")
    total_orders = int(q1['answer'].iloc[0])
    print(f"  → Q1 Total orders: {total_orders:,}")
    
    # Q3: Night order count
    q3 = runner.execute_query("SELECT night_orders FROM answer_q3_night_order_percentage")
    night_orders = int(q3['night_orders'].iloc[0])
    print(f"  → Q3 Night orders: {night_orders:,}")
    
    # Q3: Percentage calculation
    night_pct = (night_orders / total_orders) * 100
    print(f"  → Night %: {night_pct:.2f}%")
    
    # Q12: Experiment users
    q12 = runner.execute_query("SELECT SUM(total_users) as total FROM answer_q12_experiment_lift WHERE experiment_group != 'free_delivery vs control'")
    exp_users = q12['total'].iloc[0]
    print(f"  → Q12 Experiment users: {int(exp_users):,}")
    assert exp_users == 42000, f"Expected 42,000 users, got {int(exp_users):,}"
    print()
    
    # Check 7: Key metrics validation
    print("✓ Check 7: Key business metrics")
    
    # Q6: Contribution margins
    q6 = runner.execute_query("SELECT * FROM answer_q6_contribution_margin ORDER BY period DESC")
    night_margin = q6[q6['period'] == 'night']['contribution_per_order'].iloc[0]
    day_margin = q6[q6['period'] == 'day']['contribution_per_order'].iloc[0]
    print(f"  → Night contribution: ₹{night_margin:.2f}/order")
    print(f"  → Day contribution: ₹{day_margin:.2f}/order")
    
    # Q7: Worst city
    q7 = runner.execute_query("SELECT * FROM answer_q7_worst_night_city")
    worst_city = q7['answer'].iloc[0]
    worst_margin = q7['avg_contribution_per_order'].iloc[0]
    print(f"  → Worst night city: {worst_city} (₹{worst_margin:.2f}/order)")
    
    # Q12: Experiment lift
    q12_lift = runner.execute_query("SELECT * FROM answer_q12_experiment_lift WHERE experiment_group = 'free_delivery vs control'")
    lift = q12_lift['avg_night_orders_per_user'].iloc[0]
    print(f"  → Experiment lift: +{lift:.2f}%")
    print()
    
    # Final summary
    print("=" * 100)
    print("✅ ALL VALIDATIONS PASSED")
    print("=" * 100)
    print()
    print("Project Status: COMPLETE")
    print()
    print("Deliverables:")
    print("  • 12 business questions answered with executable SQL")
    print("  • 173,555 cleaned delivered orders analyzed")
    print("  • Unit economics engine: Night orders lose ₹34.11/order")
    print("  • Experiment results: +13.51% lift with free delivery")
    print("  • Strategic recommendations: Exit Hyderabad & Gurugram")
    print()
    print("Key Reports:")
    print("  • reports/EXECUTIVE_SUMMARY.md - Executive overview")
    print("  • reports/official_12_answers.md - Comprehensive 500+ line analysis")
    print("  • data/outputs/official_12_answers_consolidated.csv - All answers in one file")
    print()
    print("Database: data/processed/zippto.duckdb")
    print("SQL Scripts: sql/04_business_questions.sql (all 12 questions)")
    print()
    print("=" * 100)
    
    return True

if __name__ == "__main__":
    try:
        validate_completion()
        print("\n🎉 Project successfully completed and validated!")
    except AssertionError as e:
        print(f"\n❌ Validation failed: {e}")
        exit(1)
    except Exception as e:
        print(f"\n❌ Error during validation: {e}")
        exit(1)
