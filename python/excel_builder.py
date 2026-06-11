"""
Fleet Operations Analytics - Excel Summary Report Builder
Generates a formatted Excel workbook with pivot tables and KPI summaries
Run: python excel_builder.py
"""

import pandas as pd
import numpy as np
import os

BASE     = os.path.join(os.path.dirname(__file__), '..', 'data', 'processed')
OUT_PATH = os.path.join(os.path.dirname(__file__), '..', 'excel', 'fleet_summary.xlsx')

def build_excel():
    # Load
    vsummary = pd.read_csv(f'{BASE}/vehicle_summary.csv')
    kpis     = pd.read_csv(f'{BASE}/monthly_kpis.csv')
    trips    = pd.read_csv(f'{BASE}/trips_clean.csv', parse_dates=['departure_time'])
    maint    = pd.read_csv(f'{BASE}/maintenance_clean.csv')
    fuel     = pd.read_csv(f'{BASE}/fuel_clean.csv')

    with pd.ExcelWriter(OUT_PATH, engine='openpyxl') as writer:

        # ── Sheet 1: Executive KPI Summary ──────────────────────────────────
        exec_data = {
            'Metric': [
                'Total Vehicles', 'Active Vehicles', 'Total Trips',
                'Completed Trips', 'Total Revenue ($)', 'Total Fuel Cost ($)',
                'Total Maintenance Cost ($)', 'Avg Fleet MPG',
                'Avg Cost Per Mile ($)', 'Fleet Utilization Rate (%)'
            ],
            'Value': [
                len(vsummary),
                (vsummary['status'] == 'Active').sum(),
                len(trips),
                trips['is_completed'].sum(),
                f"${trips['revenue_usd'].sum():,.0f}",
                f"${fuel['total_cost_usd'].sum():,.0f}",
                f"${maint['cost_usd'].sum():,.0f}",
                f"{fuel['mpg_recorded'].mean():.1f}",
                f"${vsummary['cost_per_mile'].mean():.3f}",
                f"{(vsummary['status']=='Active').mean()*100:.1f}%"
            ]
        }
        pd.DataFrame(exec_data).to_excel(writer, sheet_name='Executive Summary', index=False)

        # ── Sheet 2: Monthly KPIs ────────────────────────────────────────────
        kpis_out = kpis[['period','completed_trips','total_miles','total_revenue',
                          'total_fuel_cost','total_maint_cost','total_cost',
                          'profit','profit_margin_pct','delay_rate_pct','cost_per_mile']].copy()
        kpis_out.columns = ['Period','Completed Trips','Total Miles','Revenue ($)',
                             'Fuel Cost ($)','Maint Cost ($)','Total Cost ($)',
                             'Profit ($)','Profit Margin (%)','Delay Rate (%)','Cost/Mile ($)']
        kpis_out.to_excel(writer, sheet_name='Monthly KPIs', index=False)

        # ── Sheet 3: Vehicle Type Summary ───────────────────────────────────
        vtype = vsummary.groupby('vehicle_type').agg(
            Count=('vehicle_id', 'count'),
            Avg_Miles=('total_miles', 'mean'),
            Avg_Revenue=('total_revenue', 'mean'),
            Avg_Maint_Cost=('total_maint_cost', 'mean'),
            Avg_Fuel_Cost=('total_fuel_cost', 'mean'),
            Avg_Cost_Per_Mile=('cost_per_mile', 'mean'),
        ).round(2).reset_index()
        vtype.columns = ['Vehicle Type','Count','Avg Miles','Avg Revenue ($)',
                         'Avg Maint Cost ($)','Avg Fuel Cost ($)','Avg Cost/Mile ($)']
        vtype.to_excel(writer, sheet_name='By Vehicle Type', index=False)

        # ── Sheet 4: Maintenance Summary ────────────────────────────────────
        maint_pivot = maint.groupby(['maintenance_type','priority']).agg(
            Events=('maintenance_id','count'),
            Total_Cost=('cost_usd','sum'),
            Avg_Cost=('cost_usd','mean'),
            Total_Downtime_Hrs=('downtime_hours','sum'),
        ).round(2).reset_index()
        maint_pivot.columns = ['Type','Priority','Events','Total Cost ($)','Avg Cost ($)','Downtime Hrs']
        maint_pivot.to_excel(writer, sheet_name='Maintenance Summary', index=False)

        # ── Sheet 5: Top Routes ──────────────────────────────────────────────
        trips['route'] = trips['origin_city'] + ' → ' + trips['destination_city']
        routes = trips[trips['is_completed']==1].groupby('route').agg(
            Trips=('trip_id','count'),
            Revenue=('revenue_usd','sum'),
            Avg_Revenue=('revenue_usd','mean'),
            Avg_Miles=('distance_miles','mean'),
        ).sort_values('Revenue', ascending=False).head(20).round(2).reset_index()
        routes.columns = ['Route','Total Trips','Total Revenue ($)','Avg Revenue/Trip ($)','Avg Miles']
        routes.to_excel(writer, sheet_name='Top Routes', index=False)

        # ── Sheet 6: Health Risk Summary ────────────────────────────────────
        risk = vsummary.groupby(['vehicle_type','health_risk']).agg(
            Count=('vehicle_id','count'),
            Avg_Downtime=('total_downtime_hrs','mean'),
            Avg_Maint_Cost=('total_maint_cost','mean'),
        ).round(2).reset_index()
        risk.columns = ['Vehicle Type','Risk Level','Count','Avg Downtime Hrs','Avg Maint Cost ($)']
        risk.to_excel(writer, sheet_name='Health Risk', index=False)

    print(f"✅ Excel report saved: {OUT_PATH}")

if __name__ == '__main__':
    build_excel()
