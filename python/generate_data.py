"""
Fleet Operations Analytics - Synthetic Data Generator
Generates realistic fleet management data for analytics portfolio project
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import os

np.random.seed(42)
random.seed(42)

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), '..', 'data', 'raw')
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ─── CONFIG ────────────────────────────────────────────────────────────────────
NUM_VEHICLES     = 500
NUM_DRIVERS      = 300
NUM_TRIPS        = 12000
NUM_MAINTENANCE  = 3000
NUM_FUEL         = 8000
START_DATE       = datetime(2022, 1, 1)
END_DATE         = datetime(2024, 12, 31)

VEHICLE_TYPES    = ['Semi-Truck', 'Box Truck', 'Cargo Van', 'Flatbed', 'Refrigerated']
FUEL_TYPES       = ['Diesel', 'Gasoline', 'CNG', 'Electric']
STATES           = ['PA', 'OH', 'TX', 'CA', 'FL', 'IL', 'NY', 'GA', 'MI', 'NC']
MAINTENANCE_TYPES = ['Oil Change', 'Tire Rotation', 'Brake Service', 'Engine Repair',
                     'Transmission Service', 'AC Repair', 'Battery Replacement', 'Inspection']
ROUTES = [
    ('Philadelphia', 'New York'),      ('Chicago', 'Detroit'),
    ('Houston', 'Dallas'),             ('Los Angeles', 'Phoenix'),
    ('Atlanta', 'Charlotte'),          ('Tampa', 'Orlando'),
    ('Columbus', 'Cincinnati'),        ('Denver', 'Salt Lake City'),
    ('Seattle', 'Portland'),           ('Boston', 'Providence'),
]


def random_date(start, end):
    delta = end - start
    return start + timedelta(days=random.randint(0, delta.days),
                             hours=random.randint(0, 23),
                             minutes=random.randint(0, 59))


# ─── VEHICLES ──────────────────────────────────────────────────────────────────
def generate_vehicles():
    makes  = ['Freightliner', 'Kenworth', 'Peterbilt', 'Volvo', 'Mack', 'International']
    models = ['Cascadia', 'T680', '579', 'VNL', 'Anthem', 'LT']

    records = []
    for i in range(1, NUM_VEHICLES + 1):
        vtype     = random.choice(VEHICLE_TYPES)
        fuel      = np.random.choice(FUEL_TYPES, p=[0.55, 0.25, 0.12, 0.08])
        year      = random.randint(2015, 2024)
        capacity  = {'Semi-Truck': 40000, 'Box Truck': 15000, 'Cargo Van': 4000,
                     'Flatbed': 35000, 'Refrigerated': 30000}[vtype]
        records.append({
            'vehicle_id':      f'VEH-{i:04d}',
            'vehicle_type':    vtype,
            'make':            random.choice(makes),
            'model':           random.choice(models),
            'year':            year,
            'fuel_type':       fuel,
            'license_plate':   f'{random.choice(STATES)}-{random.randint(10000,99999)}',
            'state_registered': random.choice(STATES),
            'capacity_lbs':    capacity + random.randint(-2000, 2000),
            'purchase_date':   (START_DATE - timedelta(days=random.randint(0, 365 * (2024 - year)))).strftime('%Y-%m-%d'),
            'status':          np.random.choice(['Active', 'In Maintenance', 'Retired'], p=[0.80, 0.12, 0.08]),
            'odometer_miles':  random.randint(5000, 250000),
        })

    df = pd.DataFrame(records)
    df.to_csv(os.path.join(OUTPUT_DIR, 'vehicles.csv'), index=False)
    print(f"✅ vehicles.csv        — {len(df):,} rows")
    return df


# ─── DRIVERS ───────────────────────────────────────────────────────────────────
def generate_drivers():
    first = ['James','Maria','Robert','Linda','Michael','Patricia','William','Barbara',
             'David','Susan','Richard','Jessica','Joseph','Sarah','Thomas','Karen']
    last  = ['Smith','Johnson','Williams','Brown','Jones','Garcia','Miller','Davis',
             'Wilson','Anderson','Taylor','Moore','Jackson','Martin','Lee','White']

    records = []
    for i in range(1, NUM_DRIVERS + 1):
        hire = random_date(START_DATE - timedelta(days=365 * 5), END_DATE - timedelta(days=90))
        records.append({
            'driver_id':      f'DRV-{i:04d}',
            'first_name':     random.choice(first),
            'last_name':      random.choice(last),
            'license_class':  random.choice(['CDL-A', 'CDL-B', 'CDL-C']),
            'license_state':  random.choice(STATES),
            'hire_date':      hire.strftime('%Y-%m-%d'),
            'status':         np.random.choice(['Active', 'On Leave', 'Terminated'], p=[0.82, 0.10, 0.08]),
            'years_experience': random.randint(1, 25),
            'safety_score':   round(random.uniform(70, 100), 1),
            'base_state':     random.choice(STATES),
        })

    df = pd.DataFrame(records)
    df.to_csv(os.path.join(OUTPUT_DIR, 'drivers.csv'), index=False)
    print(f"✅ drivers.csv         — {len(df):,} rows")
    return df


# ─── TRIPS ─────────────────────────────────────────────────────────────────────
def generate_trips(vehicles, drivers):
    active_v = vehicles[vehicles['status'] == 'Active']['vehicle_id'].tolist()
    active_d = drivers[drivers['status'] == 'Active']['driver_id'].tolist()

    records = []
    for i in range(1, NUM_TRIPS + 1):
        route       = random.choice(ROUTES)
        dep         = random_date(START_DATE, END_DATE - timedelta(days=1))
        dist        = random.randint(80, 950)
        speed       = random.uniform(45, 65)
        duration_h  = dist / speed
        arr         = dep + timedelta(hours=duration_h + random.uniform(0, 2))
        vtype       = vehicles.loc[vehicles['vehicle_id'] == random.choice(active_v), 'vehicle_type'].values
        cargo_type  = random.choice(['Electronics', 'Food & Beverage', 'Auto Parts',
                                     'Building Materials', 'Retail Goods', 'Chemicals', 'Empty'])
        revenue     = round(dist * random.uniform(2.5, 5.5), 2)
        records.append({
            'trip_id':          f'TRP-{i:06d}',
            'vehicle_id':       random.choice(active_v),
            'driver_id':        random.choice(active_d),
            'origin_city':      route[0],
            'destination_city': route[1],
            'departure_time':   dep.strftime('%Y-%m-%d %H:%M:%S'),
            'arrival_time':     arr.strftime('%Y-%m-%d %H:%M:%S'),
            'distance_miles':   dist,
            'duration_hours':   round(duration_h, 2),
            'cargo_type':       cargo_type,
            'cargo_weight_lbs': random.randint(1000, 38000) if cargo_type != 'Empty' else 0,
            'revenue_usd':      revenue,
            'status':           np.random.choice(['Completed', 'In Transit', 'Delayed', 'Cancelled'],
                                                  p=[0.85, 0.07, 0.06, 0.02]),
            'delay_reason':     random.choice(['Traffic', 'Weather', 'Mechanical', 'None', 'None', 'None']),
        })

    df = pd.DataFrame(records)
    df.to_csv(os.path.join(OUTPUT_DIR, 'trips.csv'), index=False)
    print(f"✅ trips.csv           — {len(df):,} rows")
    return df


# ─── MAINTENANCE ───────────────────────────────────────────────────────────────
def generate_maintenance(vehicles):
    all_v = vehicles['vehicle_id'].tolist()
    records = []
    for i in range(1, NUM_MAINTENANCE + 1):
        sched   = random_date(START_DATE, END_DATE)
        comp    = sched + timedelta(hours=random.randint(1, 72))
        cost    = round(random.uniform(150, 8500), 2)
        records.append({
            'maintenance_id':   f'MNT-{i:05d}',
            'vehicle_id':       random.choice(all_v),
            'maintenance_type': random.choice(MAINTENANCE_TYPES),
            'scheduled_date':   sched.strftime('%Y-%m-%d'),
            'completion_date':  comp.strftime('%Y-%m-%d'),
            'downtime_hours':   round((comp - sched).total_seconds() / 3600, 1),
            'cost_usd':         cost,
            'vendor':           random.choice(['FleetPro Services', 'TruckMaster', 'Road Ready Inc',
                                               'Premier Fleet', 'National Fleet Care']),
            'technician_notes': random.choice(['Routine service completed', 'Parts replaced',
                                               'Warranty repair', 'Preventive maintenance',
                                               'Emergency repair — found during inspection']),
            'priority':         random.choice(['Low', 'Medium', 'High', 'Critical']),
        })

    df = pd.DataFrame(records)
    df.to_csv(os.path.join(OUTPUT_DIR, 'maintenance.csv'), index=False)
    print(f"✅ maintenance.csv     — {len(df):,} rows")
    return df


# ─── FUEL LOGS ─────────────────────────────────────────────────────────────────
def generate_fuel(vehicles):
    all_v = vehicles['vehicle_id'].tolist()
    records = []
    for i in range(1, NUM_FUEL + 1):
        fuel_type = vehicles.loc[vehicles['vehicle_id'] == random.choice(all_v), 'fuel_type']
        gallons   = round(random.uniform(20, 200), 2)
        price     = round(random.uniform(3.20, 5.80), 3)
        records.append({
            'fuel_log_id':    f'FUEL-{i:06d}',
            'vehicle_id':     random.choice(all_v),
            'log_date':       random_date(START_DATE, END_DATE).strftime('%Y-%m-%d'),
            'fuel_type':      random.choice(FUEL_TYPES),
            'gallons':        gallons,
            'price_per_gallon': price,
            'total_cost_usd': round(gallons * price, 2),
            'odometer_miles': random.randint(10000, 280000),
            'station_state':  random.choice(STATES),
            'mpg_recorded':   round(random.uniform(5.5, 18.0), 2),
        })

    df = pd.DataFrame(records)
    df.to_csv(os.path.join(OUTPUT_DIR, 'fuel_logs.csv'), index=False)
    print(f"✅ fuel_logs.csv       — {len(df):,} rows")
    return df


# ─── MAIN ──────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    print("\n🚛 Generating Fleet Operations Dataset...\n")
    vehicles    = generate_vehicles()
    drivers     = generate_drivers()
    trips       = generate_trips(vehicles, drivers)
    maintenance = generate_maintenance(vehicles)
    fuel        = generate_fuel(vehicles)
    print(f"\n✅ All files saved to: {os.path.abspath(OUTPUT_DIR)}\n")
