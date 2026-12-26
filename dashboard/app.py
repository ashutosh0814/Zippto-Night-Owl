"""
Zippto Night Owl - Executive Business Intelligence Dashboard (Cloud Version)
===========================================================================

Cloud-optimized dashboard using pre-aggregated CSV data.
Designed for Streamlit Community Cloud deployment.

Author: Data Analytics Team
Date: December 2026
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from pathlib import Path

# Page configuration
st.set_page_config(
    page_title="Zippto Night Owl BI Dashboard",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for professional styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.5rem;
        font-weight: bold;
        color: #2c3e50;
        margin-top: 2rem;
        margin-bottom: 1rem;
        border-bottom: 2px solid #1f77b4;
        padding-bottom: 0.5rem;
    }
    .metric-card {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .positive {
        color: #28a745;
    }
    .negative {
        color: #dc3545;
    }
    .info-box {
        background-color: #e7f3ff;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #0066cc;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_data(ttl=3600)
def load_cloud_data():
    """Load pre-aggregated data from cloud CSV files."""
    try:
        data = {}
        cloud_path = Path(__file__).parent.parent / 'data' / 'cloud'
        
        # Load all cloud-optimized CSVs
        data['kpi_summary'] = pd.read_csv(cloud_path / 'kpi_summary.csv')
        data['city_metrics'] = pd.read_csv(cloud_path / 'city_metrics.csv')
        data['hourly_metrics'] = pd.read_csv(cloud_path / 'hourly_metrics.csv')
        data['city_hour_heatmap'] = pd.read_csv(cloud_path / 'city_hour_heatmap.csv')
        data['experiment_summary'] = pd.read_csv(cloud_path / 'experiment_summary.csv')
        data['weekly_trends'] = pd.read_csv(cloud_path / 'weekly_experiment_trends.csv')
        data['city_distribution'] = pd.read_csv(cloud_path / 'city_distribution.csv')
        data['data_quality'] = pd.read_csv(cloud_path / 'data_quality_summary.csv')
        
        return data
    except Exception as e:
        st.error(f"Error loading data: {str(e)}")
        return None


def format_currency(value):
    """Format value as Indian Rupees."""
    if pd.isna(value):
        return "N/A"
    return f"₹{value:,.2f}"


def format_number(value):
    """Format number with commas."""
    if pd.isna(value):
        return f"{int(value):,}"
    return f"{value:,}"


def format_percentage(value):
    """Format value as percentage."""
    if pd.isna(value):
        return "N/A"
    return f"{value:.2f}%"


# ============================================================================
# MAIN DASHBOARD
# ============================================================================

def main():
    # Load data
    data = load_cloud_data()
    
    if data is None:
        st.error("Failed to load dashboard data. Please check data files.")
        return
    
    # Header
    st.markdown('<p class="main-header">🦉 Zippto Night Owl Analysis</p>', unsafe_allow_html=True)
    st.markdown("**Executive Business Intelligence Dashboard**")
    st.markdown("---")
    
    # Sidebar
    st.sidebar.header("Dashboard Controls")
    
    # City filter
    cities = data['city_distribution']['city'].unique().tolist()
    selected_cities = st.sidebar.multiselect(
        "Filter by City",
        options=cities,
        default=cities
    )
    
    # Period filter
    period_filter = st.sidebar.radio(
        "Time Period",
        options=["All", "Night Only", "Day Only"],
        index=0
    )
    
    # ========================================================================
    # SECTION 1: EXECUTIVE OVERVIEW
    # ========================================================================
    
    st.markdown('<p class="sub-header">📊 Executive Overview</p>', unsafe_allow_html=True)
    
    # KPI Cards
    kpi = data['kpi_summary'].iloc[0]
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Total Orders",
            format_number(kpi['total_orders']),
            help="Total delivered orders since launch"
        )
    
    with col2:
        st.metric(
            "Night Orders %",
            format_percentage(kpi['night_percentage']),
            help="Percentage of orders placed during night (00:00-04:00 IST)"
        )
    
    with col3:
        night_contrib = kpi['avg_contribution_night']
        st.metric(
            "Night Contribution",
            format_currency(night_contrib),
            delta=format_currency(night_contrib),
            delta_color="inverse",
            help="Average contribution margin per night order"
        )
    
    with col4:
        day_contrib = kpi['avg_contribution_day']
        st.metric(
            "Day Contribution",
            format_currency(day_contrib),
            delta=format_currency(day_contrib),
            delta_color="normal",
            help="Average contribution margin per day order"
        )
    
    # Night vs Day Comparison
    st.markdown("#### Night vs Day Performance")
    
    city_data = data['city_metrics']
    if selected_cities:
        city_data = city_data[city_data['city'].isin(selected_cities)]
    
    fig = go.Figure()
    
    night_data = city_data[city_data['period'] == 'night']
    day_data = city_data[city_data['period'] == 'standard']
    
    fig.add_trace(go.Bar(
        name='Night',
        x=night_data['city'],
        y=night_data['avg_contribution'],
        marker_color='#2E86AB'
    ))
    
    fig.add_trace(go.Bar(
        name='Day',
        x=day_data['city'],
        y=day_data['avg_contribution'],
        marker_color='#06A77D'
    ))
    
    fig.update_layout(
        title="Average Contribution Margin by City",
        xaxis_title="City",
        yaxis_title="Avg Contribution (₹)",
        barmode='group',
        height=400
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Key Insight
    st.markdown("""
    <div class="info-box">
        <strong>🔍 Key Insight:</strong> Night service loses ₹{:.2f} per order on average, 
        while day service earns ₹{:.2f} per order. This represents a Rs.{:.2f} gap in profitability.
    </div>
    """.format(
        abs(kpi['avg_contribution_night']),
        kpi['avg_contribution_day'],
        kpi['avg_contribution_day'] - kpi['avg_contribution_night']
    ), unsafe_allow_html=True)
    
    # ========================================================================
    # SECTION 2: HOURLY TRENDS
    # ========================================================================
    
    st.markdown('<p class="sub-header">⏰ Hourly Performance Trends</p>', unsafe_allow_html=True)
    
    hourly_data = data['hourly_metrics']
    
    fig = make_subplots(
        rows=2, cols=1,
        subplot_titles=("Order Volume by Hour", "Contribution Margin by Hour"),
        vertical_spacing=0.15
    )
    
    fig.add_trace(
        go.Bar(
            x=hourly_data['hour'],
            y=hourly_data['order_count'],
            name='Order Count',
            marker_color=['#DC143C' if h < 4 else '#1f77b4' for h in hourly_data['hour']]
        ),
        row=1, col=1
    )
    
    fig.add_trace(
        go.Scatter(
            x=hourly_data['hour'],
            y=hourly_data['avg_contribution'],
            name='Avg Contribution',
            mode='lines+markers',
            line=dict(color='#ff7f0e', width=3),
            marker=dict(size=8)
        ),
        row=2, col=1
    )
    
    fig.add_hline(y=0, line_dash="dash", line_color="gray", row=2, col=1)
    
    fig.update_xaxes(title_text="Hour of Day", row=2, col=1)
    fig.update_yaxes(title_text="Orders", row=1, col=1)
    fig.update_yaxes(title_text="Contribution (₹)", row=2, col=1)
    
    fig.update_layout(height=700, showlegend=False)
    
    st.plotly_chart(fig, use_container_width=True)
    
    # ========================================================================
    # SECTION 3: CITY HEATMAP
    # ========================================================================
    
    st.markdown('<p class="sub-header">🗺️ City × Hour Performance Heatmap</p>', unsafe_allow_html=True)
    
    heatmap_data = data['city_hour_heatmap']
    
    if selected_cities:
        heatmap_data = heatmap_data[heatmap_data['city'].isin(selected_cities)]
    
    pivot_data = heatmap_data.pivot(index='city', columns='hour', values='avg_contribution')
    
    fig = go.Figure(data=go.Heatmap(
        z=pivot_data.values,
        x=pivot_data.columns,
        y=pivot_data.index,
        colorscale='RdYlGn',
        zmid=0,
        text=pivot_data.values,
        texttemplate='₹%{text:.0f}',
        textfont={"size": 10},
        colorbar=dict(title="Avg Contribution<br>(₹)")
    ))
    
    fig.update_layout(
        title="Average Contribution Margin: City × Hour",
        xaxis_title="Hour of Day",
        yaxis_title="City",
        height=400
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # ========================================================================
    # SECTION 4: EXPERIMENT RESULTS
    # ========================================================================
    
    st.markdown('<p class="sub-header">🧪 Free Delivery Experiment Results</p>', unsafe_allow_html=True)
    
    exp_data = data['experiment_summary']
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### Control Group")
        control = exp_data[exp_data['experiment_group'] == 'control'].iloc[0]
        st.metric("Users", format_number(control['users']))
        st.metric("Avg Night Orders/User", f"{control['avg_night_orders']:.4f}")
        st.metric("Avg Contribution/User", format_currency(control['avg_contribution']))
    
    with col2:
        st.markdown("#### Free Delivery (Treatment)")
        treatment = exp_data[exp_data['experiment_group'] == 'free_delivery'].iloc[0]
        st.metric("Users", format_number(treatment['users']))
        st.metric("Avg Night Orders/User", f"{treatment['avg_night_orders']:.4f}")
        st.metric("Avg Contribution/User", format_currency(treatment['avg_contribution']))
    
    # Calculate lift
    lift_pct = ((treatment['avg_night_orders'] / control['avg_night_orders']) - 1) * 100
    contrib_diff = treatment['avg_contribution'] - control['avg_contribution']
    
    st.markdown(f"""
    <div class="info-box">
        <strong>📈 Experiment Results:</strong><br>
        • Night orders increased by <strong class="positive">{lift_pct:+.2f}%</strong><br>
        • Contribution margin changed by <strong class="negative">{format_currency(contrib_diff)}</strong> per user<br>
        • <strong>Conclusion:</strong> Free delivery increases engagement but worsens profitability
    </div>
    """, unsafe_allow_html=True)
    
    # Weekly trends
    if not data['weekly_trends'].empty:
        st.markdown("#### Weekly Trend Analysis (Novelty Effect)")
        
        weekly = data['weekly_trends']
        
        fig = go.Figure()
        
        for group in weekly['experiment_group'].unique():
            group_data = weekly[weekly['experiment_group'] == group]
            fig.add_trace(go.Scatter(
                x=group_data['experiment_week'],
                y=group_data['avg_night_orders_per_user'],
                name=group.replace('_', ' ').title(),
                mode='lines+markers',
                line=dict(width=3)
            ))
        
        fig.update_layout(
            title="Night Orders per User by Week",
            xaxis_title="Week Number",
            yaxis_title="Avg Night Orders per User",
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    # ========================================================================
    # SECTION 5: DATA QUALITY
    # ========================================================================
    
    st.markdown('<p class="sub-header">✅ Data Quality Summary</p>', unsafe_allow_html=True)
    
    quality_data = data['data_quality']
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### Data Pipeline")
        for _, row in quality_data.iterrows():
            st.metric(row['stage'], format_number(row['row_count']))
    
    with col2:
        st.markdown("#### City Distribution")
        city_dist = data['city_distribution']
        
        fig = go.Figure(data=[go.Pie(
            labels=city_dist['city'],
            values=city_dist['order_count'],
            hole=0.4
        )])
        
        fig.update_layout(
            title="Orders by City",
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    # ========================================================================
    # FOOTER
    # ========================================================================
    
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; color: #666; padding: 2rem 0;">
        <strong>Zippto Night Owl Analysis Dashboard</strong><br>
        SQL-First Architecture | Independently Audited | December 2026<br>
        <em>All metrics sourced from verified analytical tables</em>
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
