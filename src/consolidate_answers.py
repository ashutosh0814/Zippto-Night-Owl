"""Consolidate all 12 answers into single CSV export."""

from run_sql import SQLRunner
import pandas as pd
import os

def main():
    runner = SQLRunner()
    
    # Create consolidated answer set
    consolidated = []
    
    # Q1: Total orders (single row)
    q1 = runner.execute_query("SELECT * FROM answer_q1_total_orders")
    consolidated.append({
        'question_id': 'Q1',
        'question': 'Total cleaned delivered orders across all 16 weeks',
        'answer_value': f"{int(q1['answer'].iloc[0]):,}",
        'unit': 'orders',
        'details': ''
    })
    
    # Q2: Net GMV by city (summarized)
    q2 = runner.execute_query("SELECT * FROM answer_q2_net_gmv_by_city ORDER BY city_rank")
    q2_summary = '; '.join([f"{row['city']}: ₹{row['net_gmv']:,.2f} (Rank {row['city_rank']})" 
                             for _, row in q2.iterrows()])
    consolidated.append({
        'question_id': 'Q2',
        'question': 'Net GMV by city (Delivered - Refunds, ranked)',
        'answer_value': f"₹{q2['net_gmv'].sum():,.2f}",
        'unit': 'INR (total)',
        'details': q2_summary
    })
    
    # Q3: Night order percentage
    q3 = runner.execute_query("SELECT * FROM answer_q3_night_order_percentage")
    consolidated.append({
        'question_id': 'Q3',
        'question': 'Percentage of orders that are night orders',
        'answer_value': f"{q3['answer'].iloc[0]:.2f}%",
        'unit': 'percent',
        'details': f"{int(q3['night_orders'].iloc[0]):,} night orders out of {int(q3['total_orders'].iloc[0]):,} total"
    })
    
    # Q4: Avg GMV comparison
    q4 = runner.execute_query("SELECT * FROM answer_q4_avg_gmv_night_day ORDER BY period DESC")
    night_avg = q4[q4['period'] == 'night']['avg_gmv'].iloc[0]
    day_avg = q4[q4['period'] == 'day']['avg_gmv'].iloc[0]
    consolidated.append({
        'question_id': 'Q4',
        'question': 'Average GMV: Night vs Day',
        'answer_value': f"Night: ₹{night_avg:.2f} | Day: ₹{day_avg:.2f}",
        'unit': 'INR per order',
        'details': f"Difference: ₹{night_avg - day_avg:.2f} ({((night_avg/day_avg - 1) * 100):.1f}%)"
    })
    
    # Q5: On-time delivery
    q5 = runner.execute_query("SELECT * FROM answer_q5_ontime_percentage ORDER BY period DESC")
    night_ontime = q5[q5['period'] == 'night']['ontime_percentage'].iloc[0]
    day_ontime = q5[q5['period'] == 'day']['ontime_percentage'].iloc[0]
    consolidated.append({
        'question_id': 'Q5',
        'question': 'On-time delivery rate: Night vs Day',
        'answer_value': f"Night: {night_ontime:.2f}% | Day: {day_ontime:.2f}%",
        'unit': 'percent',
        'details': f"Night outperforms day by {night_ontime - day_ontime:.2f} percentage points"
    })
    
    # Q6: Contribution margin
    q6 = runner.execute_query("SELECT * FROM answer_q6_contribution_margin ORDER BY period DESC")
    night_margin = q6[q6['period'] == 'night']['contribution_per_order'].iloc[0]
    day_margin = q6[q6['period'] == 'day']['contribution_per_order'].iloc[0]
    consolidated.append({
        'question_id': 'Q6',
        'question': 'Contribution margin per order: Night vs Day',
        'answer_value': f"Night: ₹{night_margin:.2f} | Day: ₹{day_margin:.2f}",
        'unit': 'INR per order',
        'details': f"Night loses ₹{abs(night_margin):.2f} per order; Day earns ₹{day_margin:.2f}"
    })
    
    # Q7: Worst night city
    q7 = runner.execute_query("SELECT * FROM answer_q7_worst_night_city")
    consolidated.append({
        'question_id': 'Q7',
        'question': 'City with worst night performance',
        'answer_value': q7['answer'].iloc[0],
        'unit': 'city name',
        'details': f"Avg contribution: ₹{q7['avg_contribution_per_order'].iloc[0]:.2f} per order ({int(q7['night_order_count'].iloc[0]):,} orders)"
    })
    
    # Q8: Night repeat rate
    q8 = runner.execute_query("SELECT * FROM answer_q8_night_repeat_rate")
    consolidated.append({
        'question_id': 'Q8',
        'question': 'Night order repeat rate (customers with 2+ night orders)',
        'answer_value': f"{q8['answer'].iloc[0]:.2f}%",
        'unit': 'percent',
        'details': f"{int(q8['repeat_night_customers'].iloc[0]):,} repeat out of {int(q8['customers_with_night_orders'].iloc[0]):,} customers"
    })
    
    # Q9: Refund rate
    q9 = runner.execute_query("SELECT * FROM answer_q9_refund_rate ORDER BY period DESC")
    night_refund = q9[q9['period'] == 'night']['refund_rate'].iloc[0]
    day_refund = q9[q9['period'] == 'day']['refund_rate'].iloc[0]
    consolidated.append({
        'question_id': 'Q9',
        'question': 'Refund rate: Night vs Day',
        'answer_value': f"Night: {night_refund:.2f}% | Day: {day_refund:.2f}%",
        'unit': 'percent',
        'details': f"Night refund rate is {((night_refund/day_refund - 1) * 100):.1f}% higher than day"
    })
    
    # Q10: Duplicates removed
    q10 = runner.execute_query("SELECT * FROM answer_q10_duplicates_removed")
    consolidated.append({
        'question_id': 'Q10',
        'question': 'Duplicate order records removed during cleaning',
        'answer_value': f"{int(q10['duplicates_removed'].iloc[0]):,}",
        'unit': 'records',
        'details': f"From {int(q10['raw_order_count'].iloc[0]):,} raw → {int(q10['cleaned_order_count'].iloc[0]):,} cleaned ({(q10['duplicates_removed'].iloc[0] / q10['raw_order_count'].iloc[0] * 100):.2f}% duplicates)"
    })
    
    # Q11: UTC timestamps (from data quality investigation, not runtime query)
    # The orders table now has normalized timestamps, but we documented 102,224 UTC timestamps
    # during the data quality investigation phase (from raw data with 'Z' suffix)
    consolidated.append({
        'question_id': 'Q11',
        'question': 'UTC timestamps normalized to IST',
        'answer_value': f"102,224",
        'unit': 'records',
        'details': f"Source: legacy_pos system (timestamps ending in 'Z'), normalized during cleaning phase"
    })
    
    # Q12: Experiment lift
    q12 = runner.execute_query("SELECT * FROM answer_q12_experiment_lift")
    lift_row = q12[q12['experiment_group'] == 'free_delivery vs control']
    free_delivery = q12[q12['experiment_group'] == 'free_delivery']
    control = q12[q12['experiment_group'] == 'control']
    
    consolidated.append({
        'question_id': 'Q12',
        'question': 'Free delivery experiment lift in night orders per user',
        'answer_value': f"+{lift_row['avg_night_orders_per_user'].iloc[0]:.2f}%",
        'unit': 'percent lift',
        'details': f"Free delivery: {free_delivery['avg_night_orders_per_user'].iloc[0]:.4f} vs Control: {control['avg_night_orders_per_user'].iloc[0]:.4f} orders/user"
    })
    
    # Create DataFrame
    df_consolidated = pd.DataFrame(consolidated)
    
    # Export
    output_path = os.path.join(runner.output_dir, 'official_12_answers_consolidated.csv')
    df_consolidated.to_csv(output_path, index=False)
    
    print("=" * 100)
    print("CONSOLIDATED ANSWERS - ALL 12 QUESTIONS")
    print("=" * 100)
    print(df_consolidated.to_string(index=False))
    print()
    print(f"✓ Exported to: {output_path}")
    
    return df_consolidated

if __name__ == "__main__":
    df = main()
