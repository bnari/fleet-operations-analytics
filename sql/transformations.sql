-- ============================================================
-- Fleet Operations Analytics - Transformations & KPI Queries
-- ============================================================

USE SCHEMA FLEET_ANALYTICS.ANALYTICS;

-- ─── 1. FLEET UTILIZATION RATE ───────────────────────────────
-- % of active vehicles that completed at least one trip per month
CREATE OR REPLACE VIEW vw_fleet_utilization AS
WITH monthly_trips AS (
    SELECT
        v.vehicle_id,
        v.vehicle_type,
        v.status,
        DATE_TRUNC('month', t.departure_time)   AS trip_month,
        COUNT(t.trip_id)                         AS trips_count,
        SUM(t.distance_miles)                    AS total_miles,
        SUM(t.revenue_usd)                       AS total_revenue
    FROM vehicles v
    LEFT JOIN trips t
        ON v.vehicle_id = t.vehicle_id
        AND t.status = 'Completed'
    WHERE v.status = 'Active'
    GROUP BY 1, 2, 3, 4
)
SELECT
    trip_month,
    vehicle_type,
    COUNT(DISTINCT vehicle_id)                                  AS total_vehicles,
    COUNT(DISTINCT CASE WHEN trips_count > 0 THEN vehicle_id END) AS utilized_vehicles,
    ROUND(
        COUNT(DISTINCT CASE WHEN trips_count > 0 THEN vehicle_id END)
        / NULLIF(COUNT(DISTINCT vehicle_id), 0) * 100, 2
    )                                                           AS utilization_rate_pct,
    SUM(total_miles)                                            AS total_miles,
    SUM(total_revenue)                                          AS total_revenue_usd
FROM monthly_trips
GROUP BY 1, 2
ORDER BY 1, 2;


-- ─── 2. COST PER MILE BY VEHICLE TYPE ────────────────────────
CREATE OR REPLACE VIEW vw_cost_per_mile AS
WITH fuel_costs AS (
    SELECT vehicle_id, SUM(total_cost_usd) AS total_fuel_cost
    FROM fuel_logs
    GROUP BY vehicle_id
),
maintenance_costs AS (
    SELECT vehicle_id, SUM(cost_usd) AS total_maint_cost
    FROM maintenance
    GROUP BY vehicle_id
),
trip_miles AS (
    SELECT vehicle_id, SUM(distance_miles) AS total_miles
    FROM trips
    WHERE status = 'Completed'
    GROUP BY vehicle_id
)
SELECT
    v.vehicle_type,
    v.fuel_type,
    COUNT(DISTINCT v.vehicle_id)                        AS vehicle_count,
    ROUND(SUM(COALESCE(fc.total_fuel_cost, 0)), 2)      AS total_fuel_cost,
    ROUND(SUM(COALESCE(mc.total_maint_cost, 0)), 2)     AS total_maint_cost,
    ROUND(SUM(COALESCE(tm.total_miles, 0)), 0)          AS total_miles,
    ROUND(
        (SUM(COALESCE(fc.total_fuel_cost, 0)) + SUM(COALESCE(mc.total_maint_cost, 0)))
        / NULLIF(SUM(tm.total_miles), 0), 3
    )                                                   AS cost_per_mile
FROM vehicles v
LEFT JOIN fuel_costs      fc ON v.vehicle_id = fc.vehicle_id
LEFT JOIN maintenance_costs mc ON v.vehicle_id = mc.vehicle_id
LEFT JOIN trip_miles      tm ON v.vehicle_id = tm.vehicle_id
GROUP BY 1, 2
ORDER BY cost_per_mile DESC;


-- ─── 3. MAINTENANCE DOWNTIME TRENDS ──────────────────────────
CREATE OR REPLACE VIEW vw_maintenance_trends AS
SELECT
    DATE_TRUNC('month', scheduled_date)     AS maint_month,
    maintenance_type,
    priority,
    COUNT(*)                                AS total_events,
    ROUND(SUM(downtime_hours), 1)           AS total_downtime_hours,
    ROUND(AVG(downtime_hours), 1)           AS avg_downtime_hours,
    ROUND(SUM(cost_usd), 2)                 AS total_cost,
    ROUND(AVG(cost_usd), 2)                 AS avg_cost
FROM maintenance
GROUP BY 1, 2, 3
ORDER BY 1 DESC, total_cost DESC;


-- ─── 4. FUEL EFFICIENCY OVER TIME ────────────────────────────
CREATE OR REPLACE VIEW vw_fuel_efficiency AS
SELECT
    DATE_TRUNC('month', log_date)   AS fuel_month,
    fuel_type,
    COUNT(*)                        AS fill_ups,
    ROUND(SUM(gallons), 2)          AS total_gallons,
    ROUND(AVG(price_per_gallon), 3) AS avg_price_per_gallon,
    ROUND(SUM(total_cost_usd), 2)   AS total_fuel_spend,
    ROUND(AVG(mpg_recorded), 2)     AS avg_mpg
FROM fuel_logs
GROUP BY 1, 2
ORDER BY 1, 2;


-- ─── 5. TOP 10 ROUTES BY REVENUE ─────────────────────────────
CREATE OR REPLACE VIEW vw_top_routes AS
SELECT
    origin_city || ' → ' || destination_city    AS route,
    COUNT(*)                                     AS total_trips,
    SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) AS completed_trips,
    ROUND(
        SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END)
        / NULLIF(COUNT(*), 0) * 100, 1
    )                                            AS completion_rate_pct,
    ROUND(SUM(revenue_usd), 2)                   AS total_revenue,
    ROUND(AVG(revenue_usd), 2)                   AS avg_revenue_per_trip,
    ROUND(AVG(distance_miles), 0)                AS avg_distance_miles,
    ROUND(AVG(duration_hours), 2)                AS avg_duration_hours
FROM trips
GROUP BY 1
ORDER BY total_revenue DESC
LIMIT 10;


-- ─── 6. DRIVER PERFORMANCE SCORECARD ─────────────────────────
CREATE OR REPLACE VIEW vw_driver_performance AS
SELECT
    d.driver_id,
    d.first_name || ' ' || d.last_name  AS driver_name,
    d.license_class,
    d.years_experience,
    d.safety_score,
    COUNT(t.trip_id)                    AS total_trips,
    SUM(t.distance_miles)               AS total_miles_driven,
    SUM(t.revenue_usd)                  AS total_revenue_generated,
    ROUND(AVG(t.revenue_usd), 2)        AS avg_revenue_per_trip,
    SUM(CASE WHEN t.status = 'Delayed' THEN 1 ELSE 0 END) AS delayed_trips,
    ROUND(
        SUM(CASE WHEN t.status = 'Delayed' THEN 1 ELSE 0 END)
        / NULLIF(COUNT(t.trip_id), 0) * 100, 1
    )                                   AS delay_rate_pct
FROM drivers d
LEFT JOIN trips t ON d.driver_id = t.driver_id
WHERE d.status = 'Active'
GROUP BY 1, 2, 3, 4, 5
ORDER BY total_revenue_generated DESC;


-- ─── 7. VEHICLE HEALTH RISK SCORE ────────────────────────────
-- Flags vehicles with high maintenance frequency as high-risk
CREATE OR REPLACE VIEW vw_vehicle_health AS
WITH maint_summary AS (
    SELECT
        vehicle_id,
        COUNT(*)                                            AS total_services,
        SUM(CASE WHEN priority IN ('High','Critical') THEN 1 ELSE 0 END) AS critical_events,
        SUM(downtime_hours)                                 AS total_downtime,
        SUM(cost_usd)                                       AS total_maint_cost,
        MAX(completion_date)                                AS last_service_date
    FROM maintenance
    GROUP BY vehicle_id
)
SELECT
    v.vehicle_id,
    v.vehicle_type,
    v.make,
    v.model,
    v.year,
    v.odometer_miles,
    v.status,
    COALESCE(ms.total_services, 0)      AS total_services,
    COALESCE(ms.critical_events, 0)     AS critical_events,
    COALESCE(ms.total_downtime, 0)      AS total_downtime_hours,
    COALESCE(ms.total_maint_cost, 0)    AS total_maint_cost,
    ms.last_service_date,
    DATEDIFF('day', ms.last_service_date, CURRENT_DATE()) AS days_since_last_service,
    CASE
        WHEN ms.critical_events >= 3 OR DATEDIFF('day', ms.last_service_date, CURRENT_DATE()) > 180
            THEN 'High Risk'
        WHEN ms.critical_events >= 1 OR DATEDIFF('day', ms.last_service_date, CURRENT_DATE()) > 90
            THEN 'Medium Risk'
        ELSE 'Low Risk'
    END                                 AS health_risk_level
FROM vehicles v
LEFT JOIN maint_summary ms ON v.vehicle_id = ms.vehicle_id
WHERE v.status != 'Retired'
ORDER BY critical_events DESC, total_downtime_hours DESC;
