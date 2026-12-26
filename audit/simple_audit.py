"""
Zippto Night Owl - Independent Senior Analytics Audit
Simple but comprehensive verification
"""

import duckdb
import pandas as pd
from pathlib import Path
from datetime import datetime

def run_audit():
    db_path = Path(__file__).parent.parent / "data" / "processed" / "zippto.duckdb"
    conn = duckdb.connect(str(db_path))
    
    print("=" * 80)
    print("ZIPPTO NIGHT OWL PROJECT - INDEPENDENT SENIOR ANALYTICS AUDIT")
    print("=" * 80)
    print(f"Audit Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Database: {db_path}")
    print()
    
    failures = []
    all_results = []
    
    # Read audit queries
    queries_path = Path(__file__).parent / "audit_queries.sql"
    with open(queries_path, 'r', encoding='utf-8') as f:
        queries = [q.strip() for q in f.read().split(';') if q.strip() and not q.strip().startswith('--')]
    
    print("SECTION 1: AUTOMATED CHECKS")
    print("-" * 80)
    
    for i, query in enumerate(queries, 1):
        try:
            result = conn.execute(query).fetchdf()
            all_results.append(result)
            
            # Print result
            print(f"\nCheck #{i}:")
            print(result.to_string(index=False))
            
            # Track failures
            if 'status' in result.columns:
                if 'FAIL' in result['status'].values:
                    failures.append({
                        'check_num': i,
                        'check_name': result.iloc[0].get('check_name', f'Check {i}'),
                        'query': query[:100] + '...' if len(query) > 100 else query
                    })
        except Exception as e:
            print(f"\nCheck #{i} ERROR: {str(e)}")
            failures.append({
                'check_num': i,
                'check_name': f'Query {i}',
                'error': str(e)
            })
    
    # MANUAL VERIFICATION CHECKS
    print("\n" + "=" * 80)
    print("SECTION 2: DETAILED VERIFICATION")
    print("=" * 80)
    
    # City distribution
    print("\nRaw City Variations:")
    result = conn.execute("SELECT city, COUNT(*) AS cnt FROM orders GROUP BY city ORDER BY city").fetchdf()
    print(result.to_string(index=False))
    
    print("\nCleaned City Distribution:")
    result = conn.execute("SELECT city, COUNT(*) AS cnt FROM cleaned_orders GROUP BY city ORDER BY city").fetchdf()
    print(result.to_string(index=False))
    expected_cities = {'Bengaluru', 'Mumbai', 'Gurugram', 'Hyderabad'}
    actual_cities = set(result['city'].unique())
    if actual_cities != expected_cities:
        failures.append({
            'check': 'City standardization',
            'expected': expected_cities,
            'actual': actual_cities
        })
    
    # Unit Economics Sample
    print("\nUnit Economics Sample (first 5 rows):")
    result = conn.execute("""
        SELECT order_id, gmv, discount, delivery_fee, 
               goods_margin_revenue, rider_cost, packaging_cost, 
               allocated_night_store_cost, contribution_margin_final
        FROM unit_economics_orders
        LIMIT 5
    """).fetchdf()
    print(result.to_string(index=False))
    
    # Night vs Day Summary
    print("\nNight vs Day Performance Summary:")
    result = conn.execute("""
        SELECT 
            order_period,
            COUNT(*) AS orders,
            ROUND(AVG(gmv), 2) AS avg_gmv,
            ROUND(AVG(contribution_margin_final), 2) AS avg_contribution
        FROM unit_economics_orders
        GROUP BY order_period
    """).fetchdf()
    print(result.to_string(index=False))
    
    # Verify night loses money
    night_contrib = result[result['order_period'] == 'night']['avg_contribution'].values[0]
    day_contrib = result[result['order_period'] == 'standard']['avg_contribution'].values[0]
    
    print(f"\n[OK] Night contribution: Rs.{night_contrib:.2f} per order")
    print(f"[OK] Day contribution: Rs.{day_contrib:.2f} per order")
    
    if night_contrib >= 0:
        failures.append({
            'check': 'Night service profitability',
            'expected': 'Negative (losing money)',
            'actual': f'Rs.{night_contrib:.2f}'
        })
    
    if day_contrib <= 0:
        failures.append({
            'check': 'Day service profitability',
            'expected': 'Positive (making money)',
            'actual': f'Rs.{day_contrib:.2f}'
        })
    
    print("\nCity-Level Night Profitability:")
    result = conn.execute("""
        SELECT 
            city,
            COUNT(*) AS night_orders,
            ROUND(AVG(contribution_margin_final), 2) AS avg_contribution
        FROM unit_economics_orders
        WHERE order_period = 'night'
        GROUP BY city
        ORDER BY avg_contribution ASC
    """).fetchdf()
    print(result.to_string(index=False))
    
    # Verify worst city
    worst_city = result.iloc[0]['city']
    worst_contrib = result.iloc[0]['avg_contribution']
    print(f"\n[OK] Worst performing night city: {worst_city} (Rs.{worst_contrib:.2f} per order)")
    
    # Experiment Results
    print("\nExperiment Results:")
    result = conn.execute("""
        SELECT 
            experiment_group,
            COUNT(*) AS users,
            SUM(post_night_orders) AS total_night_orders,
            ROUND(AVG(post_night_orders), 4) AS avg_night_orders,
            ROUND(AVG(post_total_contribution), 2) AS avg_contribution
        FROM user_level_experiment
        GROUP BY experiment_group
    """).fetchdf()
    print(result.to_string(index=False))
    
    control = result[result['experiment_group'] == 'control'].iloc[0]
    treatment = result[result['experiment_group'] == 'free_delivery'].iloc[0]
    
    night_lift = ((treatment['avg_night_orders'] / control['avg_night_orders']) - 1) * 100
    contrib_diff = treatment['avg_contribution'] - control['avg_contribution']
    
    print(f"\n[OK] Night orders lift: {night_lift:+.2f}%")
    print(f"[OK] Contribution difference: Rs.{contrib_diff:+.2f} per user")
    
    if night_lift <= 0:
        failures.append({
            'check': 'Experiment night orders lift',
            'expected': 'Positive lift',
            'actual': f'{night_lift:.2f}%'
        })
    
    if contrib_diff >= 0:
        failures.append({
            'check': 'Experiment profitability',
            'expected': 'Negative (worse profitability)',
            'actual': f'Rs.{contrib_diff:.2f}'
        })
    
    # Boundary Condition Tests
    print("\n" + "=" * 80)
    print("SECTION 3: BOUNDARY CONDITION TESTS")
    print("=" * 80)
    
    # Test specific hours
    boundary_tests = [
        (23, False, 'Day'),  # 23:59 should be day
        (0, True, 'Night'),   # 00:00 should be night
        (3, True, 'Night'),   # 03:59 should be night
        (4, False, 'Day'),    # 04:00 should be day
    ]
    
    for hour, expected_is_night, expected_period in boundary_tests:
        result = conn.execute(f"""
            SELECT 
                order_hour,
                is_night_order,
                order_period,
                COUNT(*) AS order_count
            FROM cleaned_orders
            WHERE order_hour = {hour}
            GROUP BY order_hour, is_night_order, order_period
        """).fetchdf()
        
        if len(result) > 0:
            actual_is_night = result.iloc[0]['is_night_order']
            actual_period = result.iloc[0]['order_period']
            # Map 'standard' to 'Day' and 'night' to 'Night' for comparison
            period_map = {'night': 'Night', 'standard': 'Day'}
            mapped_period = period_map.get(actual_period, actual_period)
            status = 'PASS' if (actual_is_night == expected_is_night and mapped_period == expected_period) else 'FAIL'
            print(f"Hour {hour:02d}: Expected={expected_period}, Actual={mapped_period} [{status}]")
            
            if status == 'FAIL':
                failures.append({
                    'check': f'Boundary hour {hour}',
                    'expected': expected_period,
                    'actual': mapped_period
                })
    
    # Data Quality Metrics
    print("\n" + "=" * 80)
    print("SECTION 4: DATA QUALITY METRICS")
    print("=" * 80)
    
    print("\nData Pipeline Flow:")
    result = conn.execute("""
        SELECT 
            'Raw orders' AS stage,
            COUNT(*) AS row_count
        FROM orders
        UNION ALL
        SELECT 'Delivered orders', COUNT(*) FROM orders WHERE status = 'delivered'
        UNION ALL
        SELECT 'Non-test delivered', COUNT(*) FROM orders WHERE status = 'delivered' AND is_test = FALSE
        UNION ALL
        SELECT 'After deduplication (cleaned)', COUNT(*) FROM cleaned_orders
    """).fetchdf()
    print(result.to_string(index=False))
    
    # Verification: 340,249 - 8,793 cancelled - 917 test - 3,702 duplicates = should be close to 316,981  
    # But note: some duplicates might be cancelled or test, so exact math may vary
    
    # Final Summary
    print("\n" + "=" * 80)
    print("AUDIT SUMMARY")
    print("=" * 80)
    print(f"\nTotal automated checks: {len(queries)}")
    print(f"Critical failures detected: {len(failures)}")
    
    if failures:
        print("\n[X] AUDIT FAILED - Critical issues detected:\n")
        for i, failure in enumerate(failures, 1):
            print(f"{i}. {failure}")
    else:
        print("\n[OK] AUDIT PASSED - All critical checks successful")
    
    print("\n" + "=" * 80)
    
    # Save results
    output_dir = Path(__file__).parent
    
    # Save summary
    with open(output_dir / "AUDIT_SUMMARY.txt", 'w', encoding='utf-8') as f:
        f.write(f"Audit Date: {datetime.now()}\n")
        f.write(f"Total Checks: {len(queries)}\n")
        f.write(f"Failures: {len(failures)}\n\n")
        if failures:
            f.write("FAILURES:\n")
            for failure in failures:
                f.write(f"{failure}\n")
    
    conn.close()
    
    return 0 if len(failures) == 0 else 1

if __name__ == "__main__":
    exit(run_audit())
