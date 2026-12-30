# Backup Airport Planner

A flight can leave without fuel for a backup airport when the forecast at its destination is good enough. Sometimes the forecast is wrong. This project ranks the flights that need no backup airport by rule, and it shows the dispatcher which ones may still need the fuel for one. It also suggests the backup airport.

This is a research demo on past public data. It must not be used to plan a flight.

## The rule
A US airline flight needs no alternate airport when the reports or forecasts show a ceiling of at least 2,000 feet and visibility of at least 3 miles, from one hour before to one hour after the planned arrival ([14 CFR 121.619](https://www.ecfr.gov/current/title-14/section-121.619)). The project looks only at flights that pass this rule.

## Results
The test covers July 2025 to September 2026. The question, the pass rule and the methods were committed before the test ran. It holds 368,951 arrival times at 30 airports, and 16,803 of them went below the limit.

| Method | AUC | Bad arrival times found with 5 flags for every 100 |
|---|---:|---:|
| This project | 0.923 | 7,992 |
| A model that sees only the Weather Service guidance | 0.885 | 7,472 |
| Forecast only | 0.841 | 5,406 |

1. The project found 7.0% more bad arrival times than the guidance. The 95% interval runs from 5.4% to 8.8%. The pass rule asked for 5%, so the project passed.
2. In October 2026, a month that was kept apart, it found 7.5% more, with an interval from 2.7% to 14.7%.
3. 57% of the flagged arrival times met good weather. Extra fuel there was for nothing.
4. When the destination went bad, the first backup airport stayed above the limit 90.9% of the time. The same choice made with the guidance reached 88.0%, and the nearest airport reached 66.9%. The project's choice was 159 nautical miles away on average, and the nearest airport was 81.
5. The project covered more of the real diversions than the guidance, 1,434 against 1,288. This difference is not certain, because its interval runs from 38 fewer to 312 more.

All numbers are in [reports/results.json](reports/results.json). The plan and the attempts before the test are in [specs/evaluation.md](specs/evaluation.md).

## Limits
1. The limit is a limit for planning. Most flights still land when the weather is below it.
2. Dispatchers already add backup airports by judgment. That record is not public, so the project cannot say how often it would change a decision.
3. Wind, closed runways, storms on the route, aircraft type and airline minimums are not part of the answer.
4. The public record holds no fuel data, so the project claims no dollar saving.

## Run it
The web page works with the saved replay days.
```bash
python3 -m http.server 8795 --directory web
```
To build everything again, put the monthly on-time files of the US Bureau of Transportation Statistics into `data/raw` as `YYYYMM.zip`, and `airports.csv` of OurAirports into `data`. The weather download takes several hours, because the server allows few requests.
```bash
pip install -e . -c constraints.txt
python -m backup_planner.sources
python -m backup_planner.cases
python -m backup_planner.flights
python -m backup_planner.evaluate test
python -m backup_planner.publish
python -m pytest
```

## Data
Flights: US Bureau of Transportation Statistics, Reporting Carrier On-Time Performance. Airport reports and forecasts: Iowa Environmental Mesonet. Guidance: National Weather Service, LAMP archive. Airport positions: OurAirports. No airline, airport or agency endorses this project.
