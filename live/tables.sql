CREATE TABLE backup_planner.answers (set_name STRING NOT NULL, decision_time TIMESTAMP NOT NULL, answered_at TIMESTAMP NOT NULL, airport STRING NOT NULL, lead_hours INT64 NOT NULL, arrival TIMESTAMP NOT NULL, chance FLOAT64 NOT NULL, backups STRING, facts STRING)
PARTITION BY DATE(decision_time) CLUSTER BY set_name, airport OPTIONS (description = 'One row for each answer, saved before the arrival in the live set');
CREATE TABLE backup_planner.outcomes (set_name STRING NOT NULL, decision_time TIMESTAMP NOT NULL, airport STRING NOT NULL, arrival TIMESTAMP NOT NULL, bad BOOL NOT NULL)
PARTITION BY DATE(arrival) CLUSTER BY set_name, airport OPTIONS (description = 'What the airport reports showed from one hour before to one hour after each arrival time');
CREATE TABLE backup_planner.runs (set_name STRING NOT NULL, decision_time TIMESTAMP NOT NULL, started_at TIMESTAMP NOT NULL, finished_at TIMESTAMP NOT NULL, status STRING NOT NULL, answers INT64, missing STRING, problems STRING)
PARTITION BY DATE(decision_time) OPTIONS (description = 'One row for each start of the decision program');
CREATE VIEW backup_planner.record AS
SELECT a.set_name, a.decision_time, a.answered_at, a.airport, a.lead_hours, a.arrival, a.chance, ANY_VALUE(o.bad) AS bad, TIMESTAMP_DIFF(TIMESTAMP_SUB(a.arrival, INTERVAL 1 HOUR), a.answered_at, MINUTE) AS minutes_before_the_arrival_period
FROM backup_planner.answers a LEFT JOIN backup_planner.outcomes o ON o.set_name = a.set_name AND o.airport = a.airport AND o.arrival = a.arrival
GROUP BY ALL;
