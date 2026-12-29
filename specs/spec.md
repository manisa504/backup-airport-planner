# Backup Airport Planner

## The question
The forecast is good enough, so the rule asks for no backup airport. Should this flight carry fuel for one anyway?

## The rule
A US airline flight needs a listed alternate airport unless the reports or forecasts show a ceiling of at least 2,000 feet and visibility of at least 3 miles, from one hour before to one hour after the estimated arrival (14 CFR 121.619). This project looks only at flights that pass this rule and need no alternate. It never suggests removing an alternate that the rule requires.

## Who uses it
The flight dispatcher, two to eight hours before the arrival. The dispatcher decides about the fuel. The project ranks the flights and shows the reasons.

## What it shows for each flight
1. The chance that the weather at the destination falls below 2,000 feet or 3 miles around the arrival.
2. Whether the flight is inside the share of flights that the user is ready to give backup fuel.
3. The backup airports nearby, with the distance and the same chance for each one.
4. The forecast and the last weather report behind the answer.

## Data
1. Airport weather reports (METAR) and official forecasts (TAF) from the Iowa Environmental Mesonet.
2. Automated guidance of the National Weather Service (LAMP), from its own archive. A run is 90 minutes old when it is used.
3. Airline flights from the Reporting Carrier On-Time Performance files of the US Bureau of Transportation Statistics. They are used for the test on real flights and for the web page.

The 30 destinations are the airports with the most departures, as in the Tarmac Wait project. There are 26 more airports that serve only as backups.

## Rules
1. An answer at time t uses only reports, forecasts and guidance issued before t.
2. The page replays past days and says so.
3. Every statement about fuel is a trade: it gives the flights that were right to carry it and the flights that carried it for nothing.
4. No dollar saving is claimed.

## Not covered
1. The limit is a planning limit. Most flights still land when the weather is below it.
2. Dispatchers already add alternates by judgment. That habit is not public, so the project cannot be compared with it.
3. Wind, runway closures, storms on the route and airport congestion are not part of the answer.
4. The weather minimums that each airline must use for an alternate are in its own operations specifications. The project uses the same 2,000 feet and 3 miles for a backup, which is stricter than the usual minimums for an alternate.
