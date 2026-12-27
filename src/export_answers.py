"""
Export all 12 official business question answers to CSV for dashboard
"""

import duckdb
import pandas as pd
from pathlib import Path

# Connect to database
db_path = Path(__file__).parent.parent / 'zippto.duckdb'
conn = duckdb.connect(str(db_path), read_only=True)

# Output directory
output_dir = Path(__file__).parent.parent / 'data' / 'cloud'
output_dir.mkdir(parents=True, exist_ok=True)

print("Exporting official 12 answers...")

# Export each question's answer
answers = {}

# Q1: Total orders
df = conn.execute("SELECT * FROM answer_q1_total_orders").df()
answers['q1'] = df
print(f"Q1: {df['answer'].iloc[0]:,} total orders")

# Q2: Net GMV by city
df = conn.execute("SELECT * FROM answer_q2_net_gmv_by_city ORDER BY city_rank").df()
answers['q2'] = df
print(f"Q2: Net GMV by {len(df)} cities")

# Q3: Night order percentage
df = conn.execute("SELECT * FROM answer_q3_night_order_percentage").df()
answers['q3'] = df
print(f"Q3: {df['answer'].iloc[0]:.2f}% night orders")

# Q4: Avg GMV night/day
df = conn.execute("SELECT * FROM answer_q4_avg_gmv_night_day ORDER BY period DESC").df()
answers['q4'] = df
print(f"Q4: Night ₹{df[df['period']=='night']['avg_gmv'].iloc[0]:.2f}, Day ₹{df[df['period']=='day']['avg_gmv'].iloc[0]:.2f}")

# Q5: On-time percentage
df = conn.execute("SELECT * FROM answer_q5_ontime_percentage ORDER BY period DESC").df()
answers['q5'] = df
print(f"Q5: Night {df[df['period']=='night']['ontime_percentage'].iloc[0]:.1f}%, Day {df[df['period']=='day']['ontime_percentage'].iloc[0]:.1f}%")

# Q6: Contribution margin
df = conn.execute("SELECT * FROM answer_q6_contribution_margin ORDER BY period DESC").df()
answers['q6'] = df
print(f"Q6: Night ₹{df[df['period']=='night']['contribution_per_order'].iloc[0]:.2f}, Day ₹{df[df['period']=='day']['contribution_per_order'].iloc[0]:.2f}")

# Q7: Worst night city
df = conn.execute("SELECT * FROM answer_q7_worst_night_city").df()
answers['q7'] = df
print(f"Q7: {df['answer'].iloc[0]} (₹{df['avg_contribution_per_order'].iloc[0]:.2f})")

# Q8: Night repeat rate
df = conn.execute("SELECT * FROM answer_q8_night_repeat_rate").df()
answers['q8'] = df
print(f"Q8: {df['answer'].iloc[0]:.2f}% repeat rate")

# Q9: Refund rate
df = conn.execute("SELECT * FROM answer_q9_refund_rate ORDER BY period DESC").df()
answers['q9'] = df
print(f"Q9: Night {df[df['period']=='night']['refund_rate'].iloc[0]:.2f}%, Day {df[df['period']=='day']['refund_rate'].iloc[0]:.2f}%")

# Q10: Duplicates removed
df = conn.execute("SELECT * FROM answer_q10_duplicates_removed").df()
answers['q10'] = df
print(f"Q10: {df['answer'].iloc[0]:,} duplicates removed")

# Q11: UTC timestamps
df = conn.execute("SELECT * FROM answer_q11_utc_timestamps").df()
answers['q11'] = df
print(f"Q11: {df['answer'].iloc[0]:,} UTC timestamp rows")

# Q12: Experiment lift
df = conn.execute("SELECT * FROM answer_q12_experiment_lift ORDER BY experiment_group").df()
answers['q12'] = df
control_avg = df[df['experiment_group']=='control']['avg_night_orders_per_user'].iloc[0]
treatment_avg = df[df['experiment_group']=='free_delivery']['avg_night_orders_per_user'].iloc[0]
lift = df[df['experiment_group']=='free_delivery vs control']['avg_night_orders_per_user'].iloc[0]
print(f"Q12: Control {control_avg:.4f}, Treatment {treatment_avg:.4f}, Lift {lift:.2f}%")

# Save each answer to CSV
for question, df in answers.items():
    output_file = output_dir / f'answer_{question}.csv'
    df.to_csv(output_file, index=False)
    print(f"✓ Saved {output_file.name}")

# Create consolidated answers file
all_answers = []
for question, df in answers.items():
    df_copy = df.copy()
    df_copy['question_id'] = question.upper()
    all_answers.append(df_copy)

consolidated = pd.concat(all_answers, ignore_index=True)
output_file = output_dir / 'official_12_answers.csv'
consolidated.to_csv(output_file, index=False)
print(f"✓ Saved consolidated answers to {output_file.name}")

print("\n✅ All answers exported successfully!")

conn.close()
