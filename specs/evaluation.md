# Evaluation plan

This plan was committed before any method saw the test period.

## Periods
| Use | Arrival dates |
|---|---|
| Training | January 2022 to December 2024 |
| Choices about the model | January to June 2025 |
| Test | July 2025 to September 2026 |
| Final month, opened once after everything else is fixed | October 2026 |

The final methods for the test are trained on all dates before July 1, 2025. Two earlier studies used 2021 and 2022, so the test period is new.

## Cases
One case is one destination, one decision time and one arrival time. Decision times are every three hours. Arrivals are 2, 4, 6 and 8 hours later. A case counts only when the newest forecast shows at least 2,000 feet and 3 miles for the whole two hours around the arrival, temporary and probable conditions included. A case is bad when any airport report in these two hours shows less.

## Methods
1. **Forecast only.** A logistic model on the forecast ceiling, the lowest forecast cloud, the last reported ceiling and visibility, the gap between temperature and dew point, and the hours to arrival.
2. **Weather Service guidance.** Boosted trees that see only LAMP, the airport and the hours to arrival. This is the method to beat.
3. **Model.** Boosted trees that see LAMP, the forecast and the airport reports.

## Pass rule
Both parts must hold on the test period.
1. Among the 5% of cases with the highest chance, the model finds at least 5% more bad arrivals than the Weather Service guidance, and the 95% interval stays above zero.
2. The model's AUC is at least 0.02 higher, and the 95% interval stays above zero.

The intervals resample whole dates 1,000 times with seed 20270107. Both limits come from the earlier follow-up check on 2022. They are judgments, and no published threshold supports them. If the model fails, the project publishes the Weather Service guidance and says so.

## The backup airport
For each bad arrival in the test, the project looks at the backup airports within 350 nautical miles that also pass the 2,000 feet and 3 miles rule in their own forecast. It compares two choices.
1. The nearest airport.
2. The airport that the project puts first. It is the nearest one whose chance of bad weather is at most 5%, or the one with the lowest chance when none is.

The measure is the share of choices whose weather stayed above the limit, one hour after the planned arrival. This part has no pass rule. The result is reported either way, with the extra distance.

## Also reported
1. Flights with backup fuel that met good weather, for shares of 2%, 5% and 10%.
2. Diversions of real flights among the flagged ones.
3. The same measures by airport, by hours to arrival, for winter and summer, and for cases with good weather at the decision time.
4. How well the chances match what happened.
