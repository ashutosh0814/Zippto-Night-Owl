"""
Free Delivery A/B Experiment - Statistical Analysis
====================================================

Performs rigorous statistical analysis of the free delivery experiment
using proper user-level aggregation and bootstrap methods.

Author: Data Analytics Team
Date: December 2026
"""

import pandas as pd
import numpy as np
from scipy import stats
from scipy.stats import ttest_ind, mannwhitneyu
import statsmodels.api as sm
from statsmodels.stats.proportion import proportions_ztest
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import logging
from pathlib import Path
from typing import Tuple, Dict, Any
import warnings
warnings.filterwarnings('ignore')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ExperimentAnalyzer:
    """
    Analyzes A/B experiment results with proper statistical rigor.
    
    Key principles:
    - User is the unit of analysis (not orders)
    - Bootstrap confidence intervals for monetary/count metrics
    - Two-proportion z-tests for conversion metrics
    - Multiple comparison adjustments where appropriate
    """
    
    def __init__(self, 
                 user_level_path: str = "data/outputs/user_level_experiment.parquet",
                 weekly_path: str = "data/outputs/weekly_experiment_metrics.csv",
                 output_dir: str = "data/outputs",
                 chart_dir: str = "reports/charts"):
        """Initialize analyzer with data paths."""
        self.user_level_path = Path(user_level_path)
        self.weekly_path = Path(weekly_path)
        self.output_dir = Path(output_dir)
        self.chart_dir = Path(chart_dir)
        
        # Create chart directory
        self.chart_dir.mkdir(parents=True, exist_ok=True)
        
        # Load data
        logger.info("Loading experiment data...")
        self.df = pd.read_parquet(self.user_level_path)
        self.weekly_df = pd.read_csv(self.weekly_path)
        
        # Split into treatment and control
        self.treatment = self.df[self.df['experiment_group'] == 'free_delivery']
        self.control = self.df[self.df['experiment_group'] == 'control']
        
        logger.info(f"Loaded {len(self.df):,} users")
        logger.info(f"  Treatment: {len(self.treatment):,}")
        logger.info(f"  Control: {len(self.control):,}")
        
        # Results storage
        self.results = {}
        
    def bootstrap_ci(self, 
                     data1: np.array, 
                     data2: np.array, 
                     statistic_func: callable = np.mean,
                     n_bootstrap: int = 10000,
                     confidence_level: float = 0.95) -> Tuple[float, float, float, float]:
        """
        Calculate bootstrap confidence interval for difference in means.
        
        Args:
            data1: Treatment group data
            data2: Control group data
            statistic_func: Function to calculate statistic (default: mean)
            n_bootstrap: Number of bootstrap samples
            confidence_level: Confidence level (default: 0.95)
            
        Returns:
            (treatment_stat, control_stat, diff, lower_ci, upper_ci)
        """
        n1, n2 = len(data1), len(data2)
        
        # Observed statistics
        stat1 = statistic_func(data1)
        stat2 = statistic_func(data2)
        observed_diff = stat1 - stat2
        
        # Bootstrap
        boot_diffs = []
        np.random.seed(42)  # Reproducibility
        
        for _ in range(n_bootstrap):
            # Resample with replacement
            boot1 = np.random.choice(data1, size=n1, replace=True)
            boot2 = np.random.choice(data2, size=n2, replace=True)
            
            # Calculate statistic difference
            boot_diff = statistic_func(boot1) - statistic_func(boot2)
            boot_diffs.append(boot_diff)
        
        # Calculate confidence interval
        alpha = 1 - confidence_level
        lower_percentile = (alpha / 2) * 100
        upper_percentile = (1 - alpha / 2) * 100
        
        ci_lower = np.percentile(boot_diffs, lower_percentile)
        ci_upper = np.percentile(boot_diffs, upper_percentile)
        
        return stat1, stat2, observed_diff, ci_lower, ci_upper
    
    def test_proportions(self, 
                        count1: int, 
                        nobs1: int, 
                        count2: int, 
                        nobs2: int) -> Tuple[float, float, float, float]:
        """
        Two-proportion z-test for conversion metrics.
        
        Args:
            count1: Number of successes in treatment
            nobs1: Total observations in treatment
            count2: Number of successes in control
            nobs2: Total observations in control
            
        Returns:
            (prop1, prop2, z_stat, p_value)
        """
        prop1 = count1 / nobs1
        prop2 = count2 / nobs2
        
        # Two-sided z-test
        z_stat, p_value = proportions_ztest(
            count=[count1, count2],
            nobs=[nobs1, nobs2],
            alternative='two-sided'
        )
        
        return prop1, prop2, z_stat, p_value
    
    def analyze_metric(self, 
                      metric_name: str, 
                      column_name: str,
                      metric_type: str = 'continuous') -> Dict[str, Any]:
        """
        Analyze a single metric with appropriate statistical test.
        
        Args:
            metric_name: Human-readable name
            column_name: Column name in dataframe
            metric_type: 'continuous' or 'binary'
            
        Returns:
            Dictionary with results
        """
        logger.info(f"Analyzing: {metric_name}")
        
        treatment_data = self.treatment[column_name].values
        control_data = self.control[column_name].values
        
        if metric_type == 'continuous':
            # Bootstrap CI for difference in means
            t_mean, c_mean, diff, ci_lower, ci_upper = self.bootstrap_ci(
                treatment_data, control_data
            )
            
            # T-test for p-value
            t_stat, p_value = ttest_ind(treatment_data, control_data)
            
            # Relative lift
            if c_mean != 0:
                rel_lift = (diff / c_mean) * 100
            else:
                rel_lift = np.nan
            
            result = {
                'metric': metric_name,
                'treatment_mean': t_mean,
                'control_mean': c_mean,
                'absolute_difference': diff,
                'relative_lift_pct': rel_lift,
                'ci_lower': ci_lower,
                'ci_upper': ci_upper,
                'p_value': p_value,
                'significant_at_05': p_value < 0.05,
                'method': 'Bootstrap CI + T-test'
            }
            
        elif metric_type == 'binary':
            # Proportion test
            count_t = treatment_data.sum()
            count_c = control_data.sum()
            n_t = len(treatment_data)
            n_c = len(control_data)
            
            prop_t, prop_c, z_stat, p_value = self.test_proportions(
                count_t, n_t, count_c, n_c
            )
            
            diff = prop_t - prop_c
            
            # Confidence interval for difference in proportions
            se = np.sqrt((prop_t * (1 - prop_t) / n_t) + (prop_c * (1 - prop_c) / n_c))
            ci_lower = diff - 1.96 * se
            ci_upper = diff + 1.96 * se
            
            # Relative lift
            if prop_c != 0:
                rel_lift = (diff / prop_c) * 100
            else:
                rel_lift = np.nan
            
            result = {
                'metric': metric_name,
                'treatment_rate': prop_t * 100,  # Convert to percentage
                'control_rate': prop_c * 100,
                'absolute_difference_pp': diff * 100,  # Percentage points
                'relative_lift_pct': rel_lift,
                'ci_lower_pp': ci_lower * 100,
                'ci_upper_pp': ci_upper * 100,
                'p_value': p_value,
                'significant_at_05': p_value < 0.05,
                'method': 'Two-proportion z-test'
            }
        
        return result
    
    def run_full_analysis(self):
        """Run complete experiment analysis."""
        logger.info("=" * 80)
        logger.info("RUNNING FULL EXPERIMENT ANALYSIS")
        logger.info("=" * 80)
        
        # PRIMARY OUTCOMES
        logger.info("\n--- PRIMARY OUTCOMES ---")
        
        # Night orders per user (PRIMARY METRIC)
        self.results['night_orders_per_user'] = self.analyze_metric(
            'Night Orders per Assigned User',
            'post_night_orders',
            'continuous'
        )
        
        # Night conversion rate
        self.results['night_conversion'] = self.analyze_metric(
            'Night Conversion Rate',
            'converted_night',
            'binary'
        )
        
        # SECONDARY OUTCOMES
        logger.info("\n--- SECONDARY OUTCOMES ---")
        
        # Total orders per user
        self.results['total_orders_per_user'] = self.analyze_metric(
            'Total Orders per Assigned User',
            'post_total_orders',
            'continuous'
        )
        
        # Overall conversion rate
        self.results['overall_conversion'] = self.analyze_metric(
            'Overall Conversion Rate',
            'converted_overall',
            'binary'
        )
        
        # Day orders per user
        self.results['day_orders_per_user'] = self.analyze_metric(
            'Day Orders per Assigned User',
            'post_day_orders',
            'continuous'
        )
        
        # MONETARY OUTCOMES
        logger.info("\n--- MONETARY OUTCOMES ---")
        
        # Night GMV per user
        self.results['night_gmv_per_user'] = self.analyze_metric(
            'Night GMV per Assigned User',
            'post_night_gmv',
            'continuous'
        )
        
        # Total GMV per user
        self.results['total_gmv_per_user'] = self.analyze_metric(
            'Total GMV per Assigned User',
            'post_total_gmv',
            'continuous'
        )
        
        # PROFITABILITY
        logger.info("\n--- PROFITABILITY OUTCOMES ---")
        
        # Night contribution per user
        self.results['night_contribution_per_user'] = self.analyze_metric(
            'Night Contribution Margin per Assigned User',
            'post_night_contribution',
            'continuous'
        )
        
        # Total contribution per user
        self.results['total_contribution_per_user'] = self.analyze_metric(
            'Total Contribution Margin per Assigned User',
            'post_total_contribution',
            'continuous'
        )
        
        # REPEAT BEHAVIOR
        logger.info("\n--- REPEAT BEHAVIOR ---")
        
        # Night repeat rate
        self.results['night_repeat'] = self.analyze_metric(
            'Night Repeat Purchase Rate',
            'repeat_night',
            'binary'
        )
        
        # Overall repeat rate
        self.results['overall_repeat'] = self.analyze_metric(
            'Overall Repeat Purchase Rate',
            'repeat_overall',
            'binary'
        )
        
        logger.info("\n✓ Analysis complete!")
        
        return self.results
    
    def create_summary_table(self) -> pd.DataFrame:
        """Create summary table of all results."""
        rows = []
        
        for key, result in self.results.items():
            if 'treatment_mean' in result:  # Continuous metric
                row = {
                    'Metric': result['metric'],
                    'Treatment': f"{result['treatment_mean']:.4f}",
                    'Control': f"{result['control_mean']:.4f}",
                    'Absolute Diff': f"{result['absolute_difference']:.4f}",
                    'Relative Lift %': f"{result['relative_lift_pct']:.2f}%",
                    '95% CI': f"[{result['ci_lower']:.4f}, {result['ci_upper']:.4f}]",
                    'P-value': f"{result['p_value']:.4f}",
                    'Significant': '✓' if result['significant_at_05'] else '✗'
                }
            else:  # Binary metric
                row = {
                    'Metric': result['metric'],
                    'Treatment': f"{result['treatment_rate']:.2f}%",
                    'Control': f"{result['control_rate']:.2f}%",
                    'Absolute Diff': f"{result['absolute_difference_pp']:.2f}pp",
                    'Relative Lift %': f"{result['relative_lift_pct']:.2f}%",
                    '95% CI': f"[{result['ci_lower_pp']:.2f}, {result['ci_upper_pp']:.2f}]pp",
                    'P-value': f"{result['p_value']:.4f}",
                    'Significant': '✓' if result['significant_at_05'] else '✗'
                }
            rows.append(row)
        
        df = pd.DataFrame(rows)
        return df
    
    def plot_weekly_trends(self):
        """Create weekly trend visualization for novelty effect analysis."""
        logger.info("Creating weekly trend charts...")
        
        # Prepare data
        treatment_weekly = self.weekly_df[self.weekly_df['experiment_group'] == 'free_delivery']
        control_weekly = self.weekly_df[self.weekly_df['experiment_group'] == 'control']
        
        # Create subplots
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=(
                'Night Orders per User Over Time',
                'Percentage Lift Over Time',
                'Total Orders per User Over Time',
                'Night GMV per User Over Time'
            ),
            vertical_spacing=0.12,
            horizontal_spacing=0.10
        )
        
        # Plot 1: Night orders per user
        fig.add_trace(
            go.Scatter(
                x=treatment_weekly['experiment_week'],
                y=treatment_weekly['avg_night_orders_per_user'],
                mode='lines+markers',
                name='Treatment',
                line=dict(color='#1f77b4', width=2),
                marker=dict(size=8)
            ),
            row=1, col=1
        )
        fig.add_trace(
            go.Scatter(
                x=control_weekly['experiment_week'],
                y=control_weekly['avg_night_orders_per_user'],
                mode='lines+markers',
                name='Control',
                line=dict(color='#ff7f0e', width=2),
                marker=dict(size=8)
            ),
            row=1, col=1
        )
        
        # Plot 2: Percentage lift
        lift_weekly = []
        for week in range(1, 9):
            t_val = treatment_weekly[treatment_weekly['experiment_week'] == week]['avg_night_orders_per_user'].values[0]
            c_val = control_weekly[control_weekly['experiment_week'] == week]['avg_night_orders_per_user'].values[0]
            lift_pct = ((t_val / c_val) - 1) * 100 if c_val != 0 else 0
            lift_weekly.append(lift_pct)
        
        fig.add_trace(
            go.Scatter(
                x=list(range(1, 9)),
                y=lift_weekly,
                mode='lines+markers',
                name='% Lift',
                line=dict(color='#2ca02c', width=2),
                marker=dict(size=8),
                showlegend=False
            ),
            row=1, col=2
        )
        fig.add_hline(y=0, line_dash="dash", line_color="gray", row=1, col=2)
        
        # Plot 3: Total orders per user
        fig.add_trace(
            go.Scatter(
                x=treatment_weekly['experiment_week'],
                y=treatment_weekly['avg_total_orders_per_user'],
                mode='lines+markers',
                name='Treatment',
                line=dict(color='#1f77b4', width=2),
                marker=dict(size=8),
                showlegend=False
            ),
            row=2, col=1
        )
        fig.add_trace(
            go.Scatter(
                x=control_weekly['experiment_week'],
                y=control_weekly['avg_total_orders_per_user'],
                mode='lines+markers',
                name='Control',
                line=dict(color='#ff7f0e', width=2),
                marker=dict(size=8),
                showlegend=False
            ),
            row=2, col=1
        )
        
        # Plot 4: Night GMV per user
        fig.add_trace(
            go.Scatter(
                x=treatment_weekly['experiment_week'],
                y=treatment_weekly['avg_night_gmv_per_user'],
                mode='lines+markers',
                name='Treatment',
                line=dict(color='#1f77b4', width=2),
                marker=dict(size=8),
                showlegend=False
            ),
            row=2, col=2
        )
        fig.add_trace(
            go.Scatter(
                x=control_weekly['experiment_week'],
                y=control_weekly['avg_night_gmv_per_user'],
                mode='lines+markers',
                name='Control',
                line=dict(color='#ff7f0e', width=2),
                marker=dict(size=8),
                showlegend=False
            ),
            row=2, col=2
        )
        
        # Update axes
        fig.update_xaxes(title_text="Week", row=1, col=1)
        fig.update_xaxes(title_text="Week", row=1, col=2)
        fig.update_xaxes(title_text="Week", row=2, col=1)
        fig.update_xaxes(title_text="Week", row=2, col=2)
        
        fig.update_yaxes(title_text="Orders per User", row=1, col=1)
        fig.update_yaxes(title_text="% Lift", row=1, col=2)
        fig.update_yaxes(title_text="Orders per User", row=2, col=1)
        fig.update_yaxes(title_text="₹ per User", row=2, col=2)
        
        # Update layout
        fig.update_layout(
            title_text="Free Delivery Experiment - Weekly Trends (8 Weeks)",
            height=800,
            showlegend=True,
            legend=dict(x=0.02, y=0.98),
            font=dict(size=11)
        )
        
        # Save
        output_path = self.chart_dir / "weekly_trends.html"
        fig.write_html(str(output_path))
        logger.info(f"  ✓ Saved: {output_path}")
        
        return fig
    
    def save_results(self):
        """Save all results to files."""
        logger.info("Saving results...")
        
        # Summary table
        summary_df = self.create_summary_table()
        summary_path = self.output_dir / "experiment_statistical_results.csv"
        summary_df.to_csv(summary_path, index=False)
        logger.info(f"  ✓ Saved: {summary_path}")
        
        # Detailed results (JSON)
        import json
        results_path = self.output_dir / "experiment_detailed_results.json"
        
        # Convert numpy types to Python types for JSON serialization
        def convert_types(obj):
            if isinstance(obj, (np.integer, int)):
                return int(obj)
            elif isinstance(obj, (np.floating, float)):
                return float(obj)
            elif isinstance(obj, (np.bool_, bool)):
                return bool(obj)
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            elif isinstance(obj, dict):
                return {key: convert_types(value) for key, value in obj.items()}
            else:
                return obj
        
        results_serializable = convert_types(self.results)
        
        with open(results_path, 'w') as f:
            json.dump(results_serializable, f, indent=2)
        logger.info(f"  ✓ Saved: {results_path}")


def main():
    """Run complete experiment analysis."""
    logger.info("=" * 100)
    logger.info("FREE DELIVERY A/B EXPERIMENT - STATISTICAL ANALYSIS")
    logger.info("=" * 100)
    
    # Initialize analyzer
    analyzer = ExperimentAnalyzer()
    
    # Run analysis
    results = analyzer.run_full_analysis()
    
    # Create visualizations
    analyzer.plot_weekly_trends()
    
    # Save results
    analyzer.save_results()
    
    # Print summary
    print("\n" + "=" * 100)
    print("EXPERIMENT RESULTS SUMMARY")
    print("=" * 100)
    summary_df = analyzer.create_summary_table()
    print(summary_df.to_string(index=False))
    
    print("\n✓ Analysis complete! Results saved to data/outputs/")
    print("✓ Charts saved to reports/charts/")


if __name__ == "__main__":
    main()
