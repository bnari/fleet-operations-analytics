-- ============================================================
-- Fleet Operations Analytics - Database Schema
-- Compatible with: Snowflake, PostgreSQL, SQL Server
-- ============================================================

CREATE DATABASE IF NOT EXISTS FLEET_ANALYTICS;
CREATE SCHEMA IF NOT EXISTS FLEET_ANALYTICS.RAW;
CREATE SCHEMA IF NOT EXISTS FLEET_ANALYTICS.ANALYTICS;

USE SCHEMA FLEET_ANALYTICS.RAW;

-- ─── VEHICLES ────────────────────────────────────────────────
CREATE OR REPLACE TABLE vehicles (
    vehicle_id          VARCHAR(10)     PRIMARY KEY,
    vehicle_type        VARCHAR(30)     NOT NULL,
    make                VARCHAR(30),
    model               VARCHAR(30),
    year                INT,
    fuel_type           VARCHAR(20),
    license_plate       VARCHAR(15),
    state_registered    CHAR(2),
    capacity_lbs        INT,
    purchase_date       DATE,
    status              VARCHAR(20)     DEFAULT 'Active',
    odometer_miles      INT,
    created_at          TIMESTAMP_NTZ   DEFAULT CURRENT_TIMESTAMP()
);

-- ─── DRIVERS ─────────────────────────────────────────────────
CREATE OR REPLACE TABLE drivers (
    driver_id           VARCHAR(10)     PRIMARY KEY,
    first_name          VARCHAR(50),
    last_name           VARCHAR(50),
    license_class       VARCHAR(10),
    license_state       CHAR(2),
    hire_date           DATE,
    status              VARCHAR(20)     DEFAULT 'Active',
    years_experience    INT,
    safety_score        DECIMAL(5,2),
    base_state          CHAR(2),
    created_at          TIMESTAMP_NTZ   DEFAULT CURRENT_TIMESTAMP()
);

-- ─── TRIPS ───────────────────────────────────────────────────
CREATE OR REPLACE TABLE trips (
    trip_id             VARCHAR(12)     PRIMARY KEY,
    vehicle_id          VARCHAR(10)     REFERENCES vehicles(vehicle_id),
    driver_id           VARCHAR(10)     REFERENCES drivers(driver_id),
    origin_city         VARCHAR(50),
    destination_city    VARCHAR(50),
    departure_time      TIMESTAMP_NTZ,
    arrival_time        TIMESTAMP_NTZ,
    distance_miles      INT,
    duration_hours      DECIMAL(6,2),
    cargo_type          VARCHAR(50),
    cargo_weight_lbs    INT,
    revenue_usd         DECIMAL(10,2),
    status              VARCHAR(20),
    delay_reason        VARCHAR(50),
    created_at          TIMESTAMP_NTZ   DEFAULT CURRENT_TIMESTAMP()
);

-- ─── MAINTENANCE ─────────────────────────────────────────────
CREATE OR REPLACE TABLE maintenance (
    maintenance_id      VARCHAR(10)     PRIMARY KEY,
    vehicle_id          VARCHAR(10)     REFERENCES vehicles(vehicle_id),
    maintenance_type    VARCHAR(50),
    scheduled_date      DATE,
    completion_date     DATE,
    downtime_hours      DECIMAL(6,1),
    cost_usd            DECIMAL(10,2),
    vendor              VARCHAR(50),
    technician_notes    VARCHAR(500),
    priority            VARCHAR(10),
    created_at          TIMESTAMP_NTZ   DEFAULT CURRENT_TIMESTAMP()
);

-- ─── FUEL LOGS ───────────────────────────────────────────────
CREATE OR REPLACE TABLE fuel_logs (
    fuel_log_id         VARCHAR(12)     PRIMARY KEY,
    vehicle_id          VARCHAR(10)     REFERENCES vehicles(vehicle_id),
    log_date            DATE,
    fuel_type           VARCHAR(20),
    gallons             DECIMAL(8,2),
    price_per_gallon    DECIMAL(6,3),
    total_cost_usd      DECIMAL(10,2),
    odometer_miles      INT,
    station_state       CHAR(2),
    mpg_recorded        DECIMAL(5,2),
    created_at          TIMESTAMP_NTZ   DEFAULT CURRENT_TIMESTAMP()
);
