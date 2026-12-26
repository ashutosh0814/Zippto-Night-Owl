"""Validate experiment analysis completion."""

from pathlib import Path
import pandas as pd

def validate_experiment_analysis():
    """Validate all experiment deliverables exist."""
    
    print("=" * 100)
    print("EXPERIMENT ANALYSIS VALIDATION")
    print("=" * 100)
    print()
    
    all_pass = True
    
    # Check SQL tables
    print("✓ Checking SQL Tables...")
    from run_sql import SQLRunner
    runner = SQLRunner()
    
    required_tables = [
        'user_level_experiment',
        'weekly_experiment_metrics',
        'vw_balance_group_sizes',
        'vw_experiment_outcomes'
    ]
    
    for table in required_tables:
        try:
            result = runner.execute_query(f"SELECT COUNT(*) as cnt FROM {table}")
            count = result['cnt'].iloc[0]
            print(f"  ✓ {table}: {count:,} rows")
        except Exception as e:
            print(f"  ✗ {table}: MISSING")
            all_pass = False
    print()
    
    # Check data outputs
    print("✓ Checking Data Outputs...")
    output_dir = Path("data/outputs")
    
    required_files = [
        'user_level_experiment.parquet',
        'experiment_results.csv',
        'weekly_experiment_metrics.csv',
        'weekly_experiment_lift.csv',
        'experiment_statistical_results.csv',
        'experiment_detailed_results.json'
    ]
    
    for filename in required_files:
        filepath = output_dir / filename
        if filepath.exists():
            if filepath.suffix == '.parquet':
                df = pd.read_parquet(filepath)
                print(f"  ✓ {filename}: {len(df):,} rows")
            elif filepath.suffix == '.csv':
                df = pd.read_csv(filepath)
                print(f"  ✓ {filename}: {len(df):,} rows")
            else:
                print(f"  ✓ {filename}: exists")
        else:
            print(f"  ✗ {filename}: MISSING")
            all_pass = False
    print()
    
    # Check reports
    print("✓ Checking Reports...")
    reports_dir = Path("reports")
    
    report_file = reports_dir / "experiment_report.md"
    if report_file.exists():
        size_kb = report_file.stat().st_size / 1024
        print(f"  ✓ experiment_report.md: {size_kb:.1f} KB")
    else:
        print(f"  ✗ experiment_report.md: MISSING")
        all_pass = False
    print()
    
    # Check charts
    print("✓ Checking Visualizations...")
    charts_dir = Path("reports/charts")
    
    chart_file = charts_dir / "weekly_trends.html"
    if chart_file.exists():
        size_kb = chart_file.stat().st_size / 1024
        print(f"  ✓ weekly_trends.html: {size_kb:.1f} KB")
    else:
        print(f"  ✗ weekly_trends.html: MISSING")
        all_pass = False
    print()
    
    # Validation summary
    print("=" * 100)
    if all_pass:
        print("✅ ALL VALIDATIONS PASSED - Experiment analysis complete!")
    else:
        print("❌ SOME VALIDATIONS FAILED - Review errors above")
    print("=" * 100)
    
    return all_pass

if __name__ == "__main__":
    validate_experiment_analysis()
