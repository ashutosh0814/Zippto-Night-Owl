"""
Prepare Cloud-Optimized Data for Streamlit Dashboard
====================================================
Generate lightweight aggregated datasets for Streamlit Cloud deployment.
No PII, no order IDs - only aggregated metrics.

Author: Data Analytics Team
Date: December 2026
"""

import duckdb
import pandas as pd
from pathlib import Path
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_cloud_data():
    """Generate aggregated datasets for cloud deployment."""
    
    # Database path
    db_path = Path("data/processed/zippto.duckdb")
    
    if not db_path.exists():
        logger.error(f"Database not found: {db_path}")
        logger.error("Please run load_data.py first")
        return
    
    # Output directory
    output_dir = Path("data/cloud")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    logger.info(f"Connecting to database: {db_path}")
    conn = duckdb.connect(str(db_path))
    
    # =========================================================================
    # 1. City-Level Metrics
    # =========================================================================
    logger.info("Generating city-level metrics...")
    
    city_metrics = conn.execute("""
        SELECT 
            city,
            order_period AS period,
            COUNT(*) AS order_count,
            ROUND(AVG(gmv), 2) AS avg_gmv,
            ROUND(AVG(contribution_margin_final), 2) AS avg_contribution,
            ROUND(SUM(contribution_margin_final), 2) AS total_contribution,
            ROUND(SUM(gmv), 2) AS total_gmv
        FROM unit_economics_orders
        GROUP BY city, order_period
        ORDER BY city, order_period
    """).fetchdf()
    
    city_metrics.to_csv(output_dir / "city_metrics.csv", index=False)
    logger.info(f"  Saved: city_metrics.csv ({len(city_metrics)} rows)")
    
    # =========================================================================
    # 2. Hourly Trends
    # =========================================================================
    logger.info("Generating hourly trends...")
    
    hourly_metrics = conn.execute("""
        SELECT 
            order_hour AS hour,
            order_period AS period,
            COUNT(*) AS order_count,
            ROUND(AVG(gmv), 2) AS avg_gmv,
            ROUND(AVG(contribution_margin_final), 2) AS avg_contribution
        FROM unit_economics_orders
        GROUP BY order_hour, order_period
        ORDER BY order_hour
    """).fetchdf()
    
    hourly_metrics.to_csv(output_dir / "hourly_metrics.csv", index=False)
    logger.info(f"  Saved: hourly_metrics.csv ({len(hourly_metrics)} rows)")
    
    # =========================================================================
    # 3. City x Hour Heatmap Data
    # =========================================================================
    logger.info("Generating city-hour heatmap data...")
    
    heatmap_data = conn.execute("""
        SELECT 
            city,
            order_hour AS hour,
            COUNT(*) AS order_count,
            ROUND(AVG(contribution_margin_final), 2) AS avg_contribution
        FROM unit_economics_orders
        GROUP BY city, order_hour
        ORDER BY city, order_hour
    """).fetchdf()
    
    heatmap_data.to_csv(output_dir / "city_hour_heatmap.csv", index=False)
    logger.info(f"  Saved: city_hour_heatmap.csv ({len(heatmap_data)} rows)")
    
    # =========================================================================
    # 4. Experiment Summary
    # =========================================================================
    logger.info("Generating experiment summary...")
    
    experiment_summary = conn.execute("""
        SELECT 
            experiment_group,
            COUNT(*) AS users,
            SUM(post_total_orders) AS total_orders,
            SUM(post_night_orders) AS total_night_orders,
            ROUND(AVG(post_night_orders), 4) AS avg_night_orders,
            ROUND(AVG(post_total_contribution), 2) AS avg_contribution,
            ROUND(SUM(CASE WHEN converted_overall THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS conversion_rate,
            ROUND(SUM(CASE WHEN converted_night THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS night_conversion_rate
        FROM user_level_experiment
        GROUP BY experiment_group
    """).fetchdf()
    
    experiment_summary.to_csv(output_dir / "experiment_summary.csv", index=False)
    logger.info(f"  Saved: experiment_summary.csv ({len(experiment_summary)} rows)")
    
    # =========================================================================
    # 5. Weekly Experiment Trends
    # =========================================================================
    logger.info("Generating weekly experiment trends...")
    
    weekly_trends = conn.execute("""
        SELECT * FROM weekly_experiment_metrics
        ORDER BY experiment_week, experiment_group
    """).fetchdf()
    
    if len(weekly_trends) > 0:
        weekly_trends.to_csv(output_dir / "weekly_experiment_trends.csv", index=False)
        logger.info(f"  Saved: weekly_experiment_trends.csv ({len(weekly_trends)} rows)")
    
    # =========================================================================
    # 6. KPI Summary
    # =========================================================================
    logger.info("Generating KPI summary...")
    
    kpi_summary = conn.execute("""
        SELECT 
            COUNT(*) AS total_orders,
            SUM(CASE WHEN is_night_order THEN 1 ELSE 0 END) AS night_orders,
            ROUND(100.0 * SUM(CASE WHEN is_night_order THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_percentage,
            ROUND(AVG(CASE WHEN is_night_order THEN contribution_margin_final END), 2) AS avg_contribution_night,
            ROUND(AVG(CASE WHEN NOT is_night_order THEN contribution_margin_final END), 2) AS avg_contribution_day,
            ROUND(SUM(contribution_margin_final), 2) AS total_contribution
        FROM unit_economics_orders
    """).fetchdf()
    
    kpi_summary.to_csv(output_dir / "kpi_summary.csv", index=False)
    logger.info(f"  Saved: kpi_summary.csv ({len(kpi_summary)} rows)")
    
    # =========================================================================
    # 7. City Distribution
    # =========================================================================
    logger.info("Generating city distribution...")
    
    city_distribution = conn.execute("""
        SELECT 
            city,
            COUNT(*) AS order_count,
            ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM cleaned_orders), 2) AS percentage
        FROM cleaned_orders
        GROUP BY city
        ORDER BY order_count DESC
    """).fetchdf()
    
    city_distribution.to_csv(output_dir / "city_distribution.csv", index=False)
    logger.info(f"  Saved: city_distribution.csv ({len(city_distribution)} rows)")
    
    # =========================================================================
    # 8. Data Quality Summary
    # =========================================================================
    logger.info("Generating data quality summary...")
    
    data_quality = conn.execute("""
        SELECT 
            'Raw orders' AS stage,
            (SELECT COUNT(*) FROM orders) AS row_count
        UNION ALL
        SELECT 'Delivered orders', (SELECT COUNT(*) FROM orders WHERE status = 'delivered')
        UNION ALL
        SELECT 'Cleaned orders', (SELECT COUNT(*) FROM cleaned_orders)
        UNION ALL
        SELECT 'Duplicates removed', (SELECT COUNT(*) FROM removed_duplicates)
        UNION ALL
        SELECT 'Refunds', (SELECT COUNT(*) FROM cleaned_refunds)
        UNION ALL
        SELECT 'Cancellations', (SELECT COUNT(*) FROM cleaned_cancellations)
    """).fetchdf()
    
    data_quality.to_csv(output_dir / "data_quality_summary.csv", index=False)
    logger.info(f"  Saved: data_quality_summary.csv ({len(data_quality)} rows)")
    
    # Close connection
    conn.close()
    
    # =========================================================================
    # Summary
    # =========================================================================
    logger.info("\n" + "=" * 70)
    logger.info("Cloud data generation complete!")
    logger.info("=" * 70)
    logger.info(f"\nOutput directory: {output_dir.absolute()}")
    logger.info("\nFiles created:")
    for file in output_dir.glob("*.csv"):
        size_kb = file.stat().st_size / 1024
        logger.info(f"  - {file.name} ({size_kb:.1f} KB)")
    
    total_size_mb = sum(f.stat().st_size for f in output_dir.glob("*.csv")) / (1024 * 1024)
    logger.info(f"\nTotal size: {total_size_mb:.2f} MB")
    
    if total_size_mb < 50:
        logger.info("✓ Total size is under 50MB - suitable for Streamlit Cloud")
    else:
        logger.warning("⚠ Total size exceeds 50MB - consider further optimization")
    
    logger.info("\nNext steps:")
    logger.info("1. Commit data/cloud/*.csv to GitHub repository")
    logger.info("2. Deploy dashboard to Streamlit Cloud")
    logger.info("3. Update dashboard/app.py to use cloud data files")


if __name__ == "__main__":
    create_cloud_data()
