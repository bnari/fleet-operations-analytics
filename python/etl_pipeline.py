"""
Fleet Operations Analytics - ETL Pipeline
Cleans, enriches, and transforms raw CSVs into analytics-ready datasets
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime

RAW_DIR       = os.path.join(os.path.dirname(__file__), '..', 'data', 'raw')
PROCESSED_DIR = os.path.join(os.path.dirname(__file__), '..', 'data', 'processed')
os.makedirs(PROCESSED_DIR, exist_ok=True)


def load_raw_data():
    print("📂 Loading raw data...")
    return {
        'vehicles':    pd.read_csv(os.path.join(RAW_DIR, 'vehicles.csv')),
        'drivers':     pd.read_csv(os.path.join(RAW_DIR, 'drivers.csv')),
        'trips':       pd.read_csv(os.path.join(RAW_DIR, 'trips.csv'),
                                   parse_dates=['departure_time', 'arrival_time']),
        'maintenance': pd.read_csv(os.path.join(RAW_DIR, 'maintenance.csv'),
                                   parse_dates=['scheduled_date', 'completion_date']),
        'fuel':        pd.read_csv(os.path.join(RAW_DIR, 'fuel_logs.csv'),
                                   parse_dates=['log_date']),
    }


# ─── CLEAN ───────────────────────────────────────────────────────────────────
def clean_vehicles(df):
    df = df.copy()
    df['purchase_date'] = pd.to_datetime(df['purchase_date'])
    df['vehicle_age_years'] = datetime.now().year - df['year']
    df['capacity_tons'] = (df['capacity_lbs'] / 2000).round(1)
    df.drop_duplicates(subset='vehicle_id', inplace=True)
    return df


def clean_drivers(df):
    df = df.copy()
    df['hire_date'] = pd.to_datetime(df['hire_date'])
    df['tenure_years'] = ((datetime.now() - df['hire_date']).dt.days / 365).round(1)
    df['full_name'] = df['first_name'] + ' ' + df['last_name']
    df['safety_score'] = df['safety_score'].clip(0, 100)
    df.drop_duplicates(subset='driver_id', inplace=True)
    return df


def clean_trips(df, vehicles, drivers):
    df = df.copy()
    df = df[df['vehicle_id'].isin(vehicles['vehicle_id'])]
    df = df[df['driver_id'].isin(drivers['driver_id'])]
    df['trip_year']  = df['departure_time'].dt.year
    df['trip_month'] = df['departure_time'].dt.month
    df['trip_quarter'] = df['departure_time'].dt.quarter
    df['trip_dow']   = df['departure_time'].dt.day_name()
    df['revenue_per_mile'] = (df['revenue_usd'] / df['distance_miles'].replace(0, np.nan)).round(3)
    df['is_delayed'] = (df['status'] == 'Delayed').astype(int)
    df['is_completed'] = (df['status'] == 'Completed').astype(int)
    df = df[df['distance_miles'] > 0]
    return df


def clean_maintenance(df, vehicles):
    df = df.copy()
    df = df[df['vehicle_id'].isin(vehicles['vehicle_id'])]
    df['maint_year']  = df['scheduled_date'].dt.year
    df['maint_month'] = df['scheduled_date'].dt.month
    df['cost_usd']    = df['cost_usd'].clip(lower=0)
    df['downtime_hours'] = df['downtime_hours'].clip(lower=0)
    df['is_critical'] = df['priority'].isin(['High', 'Critical']).astype(int)
    return df


def clean_fuel(df, vehicles):
    df = df.copy()
    df = df[df['vehicle_id'].isin(vehicles['vehicle_id'])]
    df['fuel_year']  = df['log_date'].dt.year
    df['fuel_month'] = df['log_date'].dt.month
    df['gallons']    = df['gallons'].clip(lower=0)
    df['mpg_recorded'] = df['mpg_recorded'].clip(lower=1, upper=50)
    return df


# ─── ENRICH / AGGREGATE ──────────────────────────────────────────────────────
def build_vehicle_summary(vehicles, trips, maintenance, fuel):
    trip_agg = trips[trips['is_completed'] == 1].groupby('vehicle_id').agg(
        total_trips=('trip_id', 'count'),
        total_miles=('distance_miles', 'sum'),
        total_revenue=('revenue_usd', 'sum'),
        avg_revenue_per_trip=('revenue_usd', 'mean'),
        delayed_trips=('is_delayed', 'sum'),
    ).round(2).reset_index()

    maint_agg = maintenance.groupby('vehicle_id').agg(
        total_services=('maintenance_id', 'count'),
        total_maint_cost=('cost_usd', 'sum'),
        total_downtime_hrs=('downtime_hours', 'sum'),
        critical_events=('is_critical', 'sum'),
    ).round(2).reset_index()

    fuel_agg = fuel.groupby('vehicle_id').agg(
        total_fuel_cost=('total_cost_usd', 'sum'),
        total_gallons=('gallons', 'sum'),
        avg_mpg=('mpg_recorded', 'mean'),
    ).round(2).reset_index()

    summary = vehicles.merge(trip_agg,  on='vehicle_id', how='left') \
                       .merge(maint_agg, on='vehicle_id', how='left') \
                       .merge(fuel_agg,  on='vehicle_id', how='left')

    summary['total_operating_cost'] = (
        summary['total_fuel_cost'].fillna(0) + summary['total_maint_cost'].fillna(0)
    ).round(2)
    summary['cost_per_mile'] = (
        summary['total_operating_cost'] / summary['total_miles'].replace(0, np.nan)
    ).round(3)
    summary['health_risk'] = np.select(
        [summary['critical_events'] >= 3, summary['critical_events'] >= 1],
        ['High Risk', 'Medium Risk'],
        default='Low Risk'
    )
    return summary


def build_monthly_kpis(trips, fuel, maintenance):
    trips_monthly = trips[trips['is_completed'] == 1].groupby(['trip_year', 'trip_month']).agg(
        completed_trips=('trip_id', 'count'),
        total_miles=('distance_miles', 'sum'),
        total_revenue=('revenue_usd', 'sum'),
        delayed_trips=('is_delayed', 'sum'),
    ).reset_index()

    fuel_monthly = fuel.groupby(['fuel_year', 'fuel_month']).agg(
        total_fuel_cost=('total_cost_usd', 'sum'),
        avg_mpg=('mpg_recorded', 'mean'),
    ).reset_index().rename(columns={'fuel_year': 'trip_year', 'fuel_month': 'trip_month'})

    maint_monthly = maintenance.groupby(['maint_year', 'maint_month']).agg(
        total_maint_cost=('cost_usd', 'sum'),
        total_downtime=('downtime_hours', 'sum'),
    ).reset_index().rename(columns={'maint_year': 'trip_year', 'maint_month': 'trip_month'})

    kpis = trips_monthly.merge(fuel_monthly,  on=['trip_year', 'trip_month'], how='left') \
                        .merge(maint_monthly, on=['trip_year', 'trip_month'], how='left')

    kpis['total_cost']       = kpis['total_fuel_cost'].fillna(0) + kpis['total_maint_cost'].fillna(0)
    kpis['profit']           = kpis['total_revenue'] - kpis['total_cost']
    kpis['profit_margin_pct'] = (kpis['profit'] / kpis['total_revenue'].replace(0, np.nan) * 100).round(1)
    kpis['delay_rate_pct']   = (kpis['delayed_trips'] / kpis['completed_trips'].replace(0, np.nan) * 100).round(1)
    kpis['cost_per_mile']    = (kpis['total_cost'] / kpis['total_miles'].replace(0, np.nan)).round(3)
    kpis['period'] = kpis['trip_year'].astype(str) + '-' + kpis['trip_month'].astype(str).str.zfill(2)
    return kpis.sort_values(['trip_year', 'trip_month'])


# ─── SAVE ────────────────────────────────────────────────────────────────────
def save(df, name):
    path = os.path.join(PROCESSED_DIR, f'{name}.csv')
    df.to_csv(path, index=False)
    print(f"  ✅ {name}.csv  ({len(df):,} rows)")


# ─── MAIN ────────────────────────────────────────────────────────────────────
def run_pipeline():
    print("\n🚛 Fleet ETL Pipeline Starting...\n")
    raw = load_raw_data()

    print("\n🔧 Cleaning...")
    vehicles    = clean_vehicles(raw['vehicles'])
    drivers     = clean_drivers(raw['drivers'])
    trips       = clean_trips(raw['trips'], vehicles, drivers)
    maintenance = clean_maintenance(raw['maintenance'], vehicles)
    fuel        = clean_fuel(raw['fuel'], vehicles)

    print("\n📊 Building analytics tables...")
    vehicle_summary = build_vehicle_summary(vehicles, trips, maintenance, fuel)
    monthly_kpis    = build_monthly_kpis(trips, fuel, maintenance)

    print("\n💾 Saving processed files...")
    save(vehicles,        'vehicles_clean')
    save(drivers,         'drivers_clean')
    save(trips,           'trips_clean')
    save(maintenance,     'maintenance_clean')
    save(fuel,            'fuel_clean')
    save(vehicle_summary, 'vehicle_summary')
    save(monthly_kpis,    'monthly_kpis')

    print(f"\n✅ Pipeline complete. Files saved to: {os.path.abspath(PROCESSED_DIR)}\n")

    # Quick KPI snapshot
    print("=" * 50)
    print("📈 FLEET KPI SNAPSHOT")
    print("=" * 50)
    print(f"  Total Vehicles:       {len(vehicles):,}")
    print(f"  Active Vehicles:      {(vehicles['status']=='Active').sum():,}")
    print(f"  Total Trips:          {len(trips):,}")
    print(f"  Completed Trips:      {trips['is_completed'].sum():,}")
    print(f"  Total Revenue:        ${trips['revenue_usd'].sum():,.0f}")
    print(f"  Total Fuel Cost:      ${fuel['total_cost_usd'].sum():,.0f}")
    print(f"  Total Maint. Cost:    ${maintenance['cost_usd'].sum():,.0f}")
    print(f"  Avg Fleet MPG:        {fuel['mpg_recorded'].mean():.1f}")
    print("=" * 50)


if __name__ == '__main__':
    run_pipeline()
