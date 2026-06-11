"""
Fleet Operations Analytics - Standalone Chart Generator
Generates all 9 charts and saves them to data/processed/
Run: python visualizations.py
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
import os
import warnings
warnings.filterwarnings('ignore')

plt.rcParams.update({'figure.dpi': 120, 'font.family': 'DejaVu Sans'})
sns.set_theme(style='whitegrid', palette='Blues_r')

BASE     = os.path.join(os.path.dirname(__file__), '..', 'data', 'processed')
OUT_DIR  = BASE

def load():
    return {
        'vehicles':    pd.read_csv(f'{BASE}/vehicles_clean.csv', parse_dates=['purchase_date']),
        'trips':       pd.read_csv(f'{BASE}/trips_clean.csv',    parse_dates=['departure_time','arrival_time']),
        'maintenance': pd.read_csv(f'{BASE}/maintenance_clean.csv', parse_dates=['scheduled_date']),
        'fuel':        pd.read_csv(f'{BASE}/fuel_clean.csv',     parse_dates=['log_date']),
        'kpis':        pd.read_csv(f'{BASE}/monthly_kpis.csv'),
        'vsummary':    pd.read_csv(f'{BASE}/vehicle_summary.csv'),
    }

def save_fig(name):
    path = os.path.join(OUT_DIR, f'{name}.png')
    plt.savefig(path, bbox_inches='tight')
    plt.close()
    print(f"  ✅ {name}.png")

def chart_fleet_composition(d):
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    tc = d['vehicles']['vehicle_type'].value_counts()
    axes[0].pie(tc, labels=tc.index, autopct='%1.1f%%',
                colors=sns.color_palette('Blues_r', len(tc)), startangle=90)
    axes[0].set_title('Fleet Composition by Vehicle Type', fontsize=13, fontweight='bold')
    sc = d['vehicles']['status'].value_counts()
    bars = axes[1].bar(sc.index, sc.values, color=['#2196F3','#FF9800','#9E9E9E'])
    axes[1].bar_label(bars, padding=3)
    axes[1].set_title('Fleet Status Distribution', fontsize=13, fontweight='bold')
    axes[1].set_ylabel('Vehicle Count')
    plt.tight_layout(); save_fig('chart_fleet_composition')

def chart_revenue_vs_cost(d):
    kpis = d['kpis']
    fig, ax = plt.subplots(figsize=(14, 5))
    x = range(len(kpis))
    ax.fill_between(x, kpis['total_revenue'], alpha=0.3, color='#2196F3', label='Revenue')
    ax.fill_between(x, kpis['total_cost'],    alpha=0.3, color='#F44336', label='Total Cost')
    ax.plot(x, kpis['total_revenue'], color='#2196F3', linewidth=2)
    ax.plot(x, kpis['total_cost'],    color='#F44336', linewidth=2)
    ax.set_xticks(range(0, len(kpis), 3))
    ax.set_xticklabels(kpis['period'].iloc[::3], rotation=45, ha='right')
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'${x/1e6:.1f}M'))
    ax.set_title('Monthly Revenue vs Operating Cost (2022–2024)', fontsize=13, fontweight='bold')
    ax.set_ylabel('USD'); ax.legend()
    plt.tight_layout(); save_fig('chart_revenue_vs_cost')

def chart_cost_per_mile(d):
    cpm = d['vsummary'].groupby('vehicle_type')['cost_per_mile'].mean().sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.barh(cpm.index, cpm.values, color=sns.color_palette('Blues_r', len(cpm)))
    ax.bar_label(bars, fmt='$%.3f', padding=4)
    ax.set_xlabel('Average Cost Per Mile (USD)')
    ax.set_title('Average Cost Per Mile by Vehicle Type', fontsize=13, fontweight='bold')
    ax.invert_yaxis()
    plt.tight_layout(); save_fig('chart_cost_per_mile')

def chart_maintenance_cost(d):
    mc = d['maintenance'].groupby('maintenance_type')['cost_usd'].sum().sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(11, 5))
    bars = ax.bar(mc.index, mc.values / 1e6, color=sns.color_palette('Blues_r', len(mc)))
    ax.bar_label(bars, fmt='$%.2fM', padding=3)
    ax.set_title('Total Maintenance Cost by Service Type', fontsize=13, fontweight='bold')
    ax.set_ylabel('Total Cost (Millions USD)')
    ax.set_xticklabels(mc.index, rotation=30, ha='right')
    plt.tight_layout(); save_fig('chart_maintenance_cost')

def chart_fuel_efficiency(d):
    fuel = d['fuel'].copy()
    fuel['period'] = fuel['log_date'].dt.to_period('Q').astype(str)
    mpg = fuel.groupby(['period','fuel_type'])['mpg_recorded'].mean().reset_index()
    fig, ax = plt.subplots(figsize=(13, 5))
    for ft in mpg['fuel_type'].unique():
        sub = mpg[mpg['fuel_type'] == ft]
        ax.plot(sub['period'], sub['mpg_recorded'], marker='o', label=ft, linewidth=2)
    ax.set_title('Average MPG by Fuel Type (Quarterly)', fontsize=13, fontweight='bold')
    ax.set_ylabel('Miles Per Gallon')
    periods = mpg['period'].unique()
    ax.set_xticks(range(len(periods)))
    ax.set_xticklabels(periods, rotation=45, ha='right')
    ax.legend(title='Fuel Type')
    plt.tight_layout(); save_fig('chart_fuel_efficiency')

def chart_delay_dow(d):
    trips = d['trips']
    day_order = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
    dd = trips.groupby('trip_dow').agg(total=('trip_id','count'), delayed=('is_delayed','sum')).reindex(day_order)
    dd['delay_rate'] = (dd['delayed'] / dd['total'] * 100).round(1)
    fig, ax = plt.subplots(figsize=(10, 5))
    colors = ['#F44336' if v > dd['delay_rate'].mean() else '#2196F3' for v in dd['delay_rate']]
    bars = ax.bar(dd.index, dd['delay_rate'], color=colors)
    ax.bar_label(bars, fmt='%.1f%%', padding=3)
    ax.axhline(dd['delay_rate'].mean(), color='gray', linestyle='--', label='Average')
    ax.set_title('Trip Delay Rate by Day of Week', fontsize=13, fontweight='bold')
    ax.set_ylabel('Delay Rate (%)'); ax.legend()
    plt.tight_layout(); save_fig('chart_delay_by_dow')

def chart_health_risk(d):
    risk = d['vsummary']['health_risk'].value_counts()
    color_map = {'Low Risk': '#4CAF50', 'Medium Risk': '#FF9800', 'High Risk': '#F44336'}
    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(risk.index, risk.values, color=[color_map.get(r, '#2196F3') for r in risk.index])
    ax.bar_label(bars, padding=3)
    ax.set_title('Vehicle Health Risk Distribution', fontsize=13, fontweight='bold')
    ax.set_ylabel('Number of Vehicles')
    plt.tight_layout(); save_fig('chart_health_risk')

def chart_top_routes(d):
    trips = d['trips'].copy()
    trips['route'] = trips['origin_city'] + ' → ' + trips['destination_city']
    tr = trips[trips['is_completed']==1].groupby('route')['revenue_usd'].sum().sort_values(ascending=False).head(10)
    fig, ax = plt.subplots(figsize=(11, 6))
    bars = ax.barh(tr.index, tr.values / 1e6, color=sns.color_palette('Blues_r', 10))
    ax.bar_label(bars, fmt='$%.2fM', padding=4)
    ax.set_xlabel('Total Revenue (Millions USD)')
    ax.set_title('Top 10 Routes by Total Revenue', fontsize=13, fontweight='bold')
    ax.invert_yaxis()
    plt.tight_layout(); save_fig('chart_top_routes')

def chart_correlation(d):
    cols = ['total_trips','total_miles','total_revenue','total_maint_cost',
            'total_fuel_cost','avg_mpg','cost_per_mile','total_downtime_hrs']
    corr = d['vsummary'][cols].corr()
    fig, ax = plt.subplots(figsize=(10, 8))
    sns.heatmap(corr, annot=True, fmt='.2f', cmap='Blues', ax=ax, linewidths=0.5, square=True)
    ax.set_title('KPI Correlation Matrix — Vehicle Summary', fontsize=13, fontweight='bold')
    plt.tight_layout(); save_fig('chart_correlation_heatmap')

if __name__ == '__main__':
    print('\n📊 Generating Fleet Analytics Charts...\n')
    d = load()
    chart_fleet_composition(d)
    chart_revenue_vs_cost(d)
    chart_cost_per_mile(d)
    chart_maintenance_cost(d)
    chart_fuel_efficiency(d)
    chart_delay_dow(d)
    chart_health_risk(d)
    chart_top_routes(d)
    chart_correlation(d)
    print(f'\n✅ All charts saved to: {OUT_DIR}\n')
