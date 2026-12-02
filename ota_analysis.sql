-- ============================================================================
-- Pyro Internship Assignment - Part C: MySQL 8 SQL Analysis (Questions 8-12)
-- Target DBMS: MySQL 8.0+
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Question 8: Create OTA_REPORT table and load the sample data
-- Note: TIMSI is VARCHAR(15) rather than BIGINT so leading zeros
--       (e.g., '001010000000001') are preserved.
-- ----------------------------------------------------------------------------
DROP TABLE IF EXISTS OTA_REPORT;

CREATE TABLE OTA_REPORT (
    TIMSI       VARCHAR(15) NOT NULL,
    MSG_SEQ     INT         NOT NULL,
    CDT         DATETIME    NOT NULL,
    MDT         DATETIME    NULL,
    DLR_STATUS  VARCHAR(20) NOT NULL,
    PRIMARY KEY (TIMSI, MSG_SEQ),
    CONSTRAINT chk_dlr_status CHECK (DLR_STATUS IN ('DELIVERED', 'FAILED'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT INTO OTA_REPORT (TIMSI, MSG_SEQ, CDT, MDT, DLR_STATUS) VALUES
    ('001010000000001', 1, '2026-11-01 10:00:00', '2026-11-01 10:00:40', 'DELIVERED'),
    ('001010000000001', 2, '2026-11-01 10:00:05', '2026-11-01 10:01:30', 'DELIVERED'),
    ('001010000000002', 1, '2026-11-01 10:02:00', '2026-11-01 10:04:10', 'DELIVERED'),
    ('001010000000002', 2, '2026-11-01 10:02:10', '2026-11-01 10:06:20', 'DELIVERED'),
    ('001010000000003', 1, '2026-11-01 10:05:00', '2026-11-01 10:07:00', 'DELIVERED'),
    ('001010000000003', 2, '2026-11-01 10:05:30', '2026-11-01 10:12:45', 'DELIVERED'),
    ('001010000000004', 1, '2026-11-01 10:10:00', '2026-11-01 10:22:10', 'DELIVERED'),
    ('001010000000005', 1, '2026-11-01 10:15:00', '2026-11-01 10:20:00', 'DELIVERED'),
    ('001010000000005', 2, '2026-11-01 10:15:20', '2026-11-01 10:48:30', 'DELIVERED'),
    ('001010000000006', 1, '2026-11-01 10:20:00', '2026-11-01 12:05:00', 'DELIVERED'),
    ('001010000000007', 1, '2026-11-01 10:30:00', '2026-11-01 10:33:00', 'DELIVERED'),
    ('001010000000008', 1, '2026-11-01 10:40:00', NULL,                  'FAILED');


-- ----------------------------------------------------------------------------
-- Question 9: Delivery time for each TIMSI from its first CDT to its last MDT,
--             in seconds and in minutes.
-- Edge-case handling:
--   - Only DELIVERED rows with a non-NULL MDT count toward completion.
--   - If a TIMSI has any FAILED or missing-MDT message, delivery time is NULL
--     so incomplete/failed OTA sequences are not reported as delivered.
-- ----------------------------------------------------------------------------
WITH timsi_summary AS (
    SELECT
        TIMSI,
        COUNT(*) AS total_msgs,
        SUM(CASE WHEN DLR_STATUS = 'DELIVERED' AND MDT IS NOT NULL THEN 1 ELSE 0 END) AS delivered_msgs,
        MIN(CDT) AS first_cdt,
        MAX(CASE WHEN DLR_STATUS = 'DELIVERED' THEN MDT END) AS last_delivered_mdt
    FROM OTA_REPORT
    GROUP BY TIMSI
)
SELECT
    TIMSI,
    first_cdt,
    CASE
        WHEN delivered_msgs = total_msgs THEN last_delivered_mdt
        ELSE NULL
    END AS last_mdt,
    CASE
        WHEN delivered_msgs = total_msgs
            THEN TIMESTAMPDIFF(SECOND, first_cdt, last_delivered_mdt)
        ELSE NULL
    END AS delivery_seconds,
    CASE
        WHEN delivered_msgs = total_msgs
            THEN ROUND(TIMESTAMPDIFF(SECOND, first_cdt, last_delivered_mdt) / 60.0, 2)
        ELSE NULL
    END AS delivery_minutes
FROM timsi_summary
ORDER BY TIMSI;


-- ----------------------------------------------------------------------------
-- Question 10: Classify delivered TIMSIs into 5 time slots and compute
--              count, percentage, and cumulative percentage.
-- Slot boundaries (in seconds):
--   0-5 min     : 0 <= sec <= 300
--   5-10 min    : 300 < sec <= 600
--   10-15 min   : 600 < sec <= 900
--   15-60 min   : 900 < sec <= 3600
--   over 60 min : sec > 3600
-- Note: LEFT JOIN against all_slots ensures all 5 slots appear even with 0 count.
--       Cumulative percentage divides cumulative count by total to avoid rounding drift.
-- ----------------------------------------------------------------------------
WITH all_slots AS (
    SELECT 1 AS slot_order, '0-5 min'     AS time_slot UNION ALL
    SELECT 2 AS slot_order, '5-10 min'    AS time_slot UNION ALL
    SELECT 3 AS slot_order, '10-15 min'   AS time_slot UNION ALL
    SELECT 4 AS slot_order, '15-60 min'   AS time_slot UNION ALL
    SELECT 5 AS slot_order, 'over 60 min' AS time_slot
),
delivered_timsis AS (
    SELECT
        TIMSI,
        TIMESTAMPDIFF(SECOND, MIN(CDT), MAX(MDT)) AS delivery_seconds
    FROM OTA_REPORT
    GROUP BY TIMSI
    HAVING COUNT(*) = SUM(CASE WHEN DLR_STATUS = 'DELIVERED' AND MDT IS NOT NULL THEN 1 ELSE 0 END)
       AND TIMESTAMPDIFF(SECOND, MIN(CDT), MAX(MDT)) >= 0
),
assigned_slots AS (
    SELECT
        TIMSI,
        CASE
            WHEN delivery_seconds <= 300  THEN 1
            WHEN delivery_seconds <= 600  THEN 2
            WHEN delivery_seconds <= 900  THEN 3
            WHEN delivery_seconds <= 3600 THEN 4
            ELSE 5
        END AS slot_order
    FROM delivered_timsis
),
slot_counts AS (
    SELECT
        a.slot_order,
        a.time_slot,
        COUNT(s.TIMSI) AS timsi_count
    FROM all_slots a
    LEFT JOIN assigned_slots s ON a.slot_order = s.slot_order
    GROUP BY a.slot_order, a.time_slot
)
SELECT
    time_slot,
    timsi_count,
    ROUND(
        100.0 * timsi_count / NULLIF(SUM(timsi_count) OVER (), 0),
        2
    ) AS percentage,
    ROUND(
        100.0 * SUM(timsi_count) OVER (ORDER BY slot_order)
              / NULLIF(SUM(timsi_count) OVER (), 0),
        2
    ) AS cumulative_percentage
FROM slot_counts
ORDER BY slot_order;


-- ----------------------------------------------------------------------------
-- Question 11: List the TIMSIs that were never delivered.
-- A TIMSI is "never delivered" when zero of its rows have DLR_STATUS = 'DELIVERED'
-- with a non-NULL MDT.
-- ----------------------------------------------------------------------------
SELECT
    TIMSI,
    COUNT(*) AS attempts,
    MIN(CDT) AS first_attempt_cdt,
    MAX(DLR_STATUS) AS last_status
FROM OTA_REPORT
GROUP BY TIMSI
HAVING SUM(CASE WHEN DLR_STATUS = 'DELIVERED' AND MDT IS NOT NULL THEN 1 ELSE 0 END) = 0
ORDER BY TIMSI;


-- ----------------------------------------------------------------------------
-- Question 12: Why TIMESTAMPDIFF(SECOND, ...) instead of TIMESTAMPDIFF(MINUTE, ...)?
-- TIMESTAMPDIFF(MINUTE, ...) truncates fractional minutes toward zero (for example,
-- 5 min 45 sec returns 5, and 40 sec returns 0), which misclassifies boundary cases
-- like 5 min 10 sec into the 0-5 min slot instead of 5-10 min. Using SECOND keeps
-- exact duration for strict slot boundaries (<= 300s, <= 600s, etc.) and accurate
-- fractional minutes via seconds / 60.0.
-- ----------------------------------------------------------------------------
