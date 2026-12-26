"""Export all 12 official business question answers."""

from run_sql import SQLRunner
import pandas as pd
import os

def main():
    runner = SQLRunner()
    
    # List of all answer views (exact names from SQL file)
    answer_views = [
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
    
    all_results = {}
    
    print("=" * 80)
    print("ZIPPTO NIGHT OWL - OFFICIAL 12 BUSINESS QUESTIONS")
    print("=" * 80)
    print()
    
    for i, view_name in enumerate(answer_views, 1):
        try:
            print(f"Q{i}: Querying {view_name}...")
            result = runner.execute_query(f"SELECT * FROM {view_name}")
            all_results[f"Q{i}"] = result
            print(result)
            print()
        except Exception as e:
            print(f"ERROR querying {view_name}: {e}")
            print()
    
    # Export each answer to CSV
    output_dir = runner.output_dir
    
    for q_num, df in all_results.items():
        filename = f"official_answer_{q_num.lower()}.csv"
        filepath = os.path.join(output_dir, filename)
        df.to_csv(filepath, index=False)
        print(f"✓ Exported {filename}")
    
    print()
    print(f"All answers exported to {output_dir}")
    
    return all_results

if __name__ == "__main__":
    results = main()
