# Backup Airport Planner

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/readme/hero-still.webp">
  <img src="docs/readme/hero.webp" width="100%" alt="Flights approach San Diego on the evening of October 30, 2025. Fog arrives at about 8:30 pm, and orange dots turn away to other airports.">
</picture>

A flight can leave without fuel for a backup airport when the forecast at its destination is good enough. Sometimes the forecast is wrong. This project ranks the flights that need no backup airport by rule. It shows the dispatcher which ones may still need the fuel for one, and it suggests the backup airport.

This is a research demo by Manisha Shah on public data. It must not be used to plan a flight. No airline, airport or agency endorses it.

**[Read the story page](https://manisa504.github.io/backup-airport-planner/)** · **[Watch the film, 85 seconds](https://manisa504.github.io/backup-airport-planner/#film)**

**Contents:** [Business problem](#the-business-problem) · [Engineering solution](#the-engineering-solution) · [The application](#the-application) · [Results](#results) · [Architecture](#architecture) · [Failure and recovery](#failure-and-recovery) · [Decisions](#design-decisions-and-what-each-one-cost) · [Delivery](#delivery) · [What did not work](#what-did-not-work) · [Limits](#known-limits) · [Run it](#run-it)

## The business problem
**A good forecast lets a flight leave without fuel for a second airport, and nobody can see which of these forecasts will be wrong.** Before each flight, an airline dispatcher and the captain plan the fuel. They have to weigh these questions:

| Question before departure | What depends on it |
|---|---|
| Does the rule ask for a backup airport? | It does not when reports or forecasts show a ceiling of at least 2,000 feet and visibility of at least 3 miles, from one hour before to one hour after the arrival. |
| Should this flight carry the fuel anyway? | With the fuel, the crew can wait longer or fly to a second airport. The fuel is heavy, so the flight burns more to carry it. |
| Which airport should be the backup? | The nearest one often has the same fog or the same storm. |
| Which flights deserve a closer look? | One dispatcher plans many flights, and most forecasts are right. |

The weather limit comes from [14 CFR 121.619](https://www.law.cornell.edu/cfr/text/14/121.619). When a backup airport is required, [14 CFR 121.639](https://www.law.cornell.edu/cfr/text/14/121.639) asks for the fuel to reach it.

**How often it happens.** From July 2025 to September 2026, the public records hold 4,720,595 flights to 30 large US airports for which the forecast was good enough. About 1 in 25 of them met weather below the limit. These flights diverted almost nine times as often as the others.

### One evening in San Diego
On October 30, 2025, the forecast at 5 pm showed visibility of 6 miles or more until midnight. By rule, a flight that arrived before 11 pm needed no backup airport. The fog came at about 8:30 pm. At 9:13 pm the airport reported one eighth of a mile. Of the 44 flights planned to arrive between 8 and 11 pm, 17 diverted.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/readme/evening-still.webp">
  <img src="docs/readme/evening.webp" width="100%" alt="A chart from 5 pm to 11:30 pm. The forecast stays at 6 miles or more. The reported visibility falls below the limit of 3 miles at about 8:20 pm and returns at about 10:30 pm.">
</picture>

At 5 pm, the project gave a 75% chance of weather below the limit for arrivals from 8 to 10 pm. The hourly guidance of the National Weather Service gave 75% as well, so the warning was there for a dispatcher who opened it. The project put Ontario first as the backup, 82 nautical miles away, and the weather there stayed good. The records do not say how much fuel each flight carried. I chose this evening from the 30 replay days because the fog came fast and many flights diverted.

### What the project adds
A dispatcher can already read the forecast and the guidance. The test compared both with the project.

| Way to find the flights | Bad arrival times found with 5 flags for every 100 |
|---|---:|
| Official forecast only | 5,406 |
| Hourly guidance of the Weather Service | 7,472 |
| **This project** | 7,992 |

## The engineering solution
A program on one computer learns from past weather and saves a trained model. In Google Cloud, two small programs start on a schedule. One keeps the public weather files. The other answers for arrivals that have not happened yet and saves each answer once.

![Public archives become a tested model in the upper row. On Google Cloud, two schedules start two jobs that keep files in Cloud Storage and answers in BigQuery.](site/diagrams/system.webp)

| Engineering problem | What was built | How it was checked |
|---|---|---|
| A model trained on past data can see the future by mistake. | [cases.py](src/backup_planner/cases.py) uses only reports and forecasts that were at least 10 minutes old at the decision time. | Tests add later reports and forecasts and require that no fact moves. |
| The live sources differ from the archives that trained the model. | [live_sources.py](src/backup_planner/live_sources.py) writes live reports and forecasts the same way as the archive. | 3,331 of 3,332 reports and all 51 forecasts were equal. |
| A schedule can start the same decision twice. | [live.py](src/backup_planner/live.py) names each save after its decision, and BigQuery accepts a name only once. | Eight of eight second starts added no answer. |
| A source can be missing or damaged. | The program gives no answer for this decision, saves the reason and continues with the next one. | One missing and one damaged source gave no answer, and the other six decisions were saved. |
| The nearest airport can have the same fog. | [backups.py](src/backup_planner/backups.py) chooses by the backup's own chance of bad weather and then by distance. | The choice stayed good 90.9% of the time, and the nearest airport 66.9%. |

**Tools:** Python, pandas and scikit-learn for the data and the model. Cloud Scheduler, Cloud Run jobs, Cloud Storage and BigQuery for the live system. Plain JavaScript for the web page.

### How one flight gets its answer
1. **Apply the rule.** An arrival time counts only when the newest forecast is good for the whole two hours, temporary conditions included.
2. **Collect the facts.** They come from the last airport reports, the official forecast, the hourly guidance and the six nearest airports.
3. **Estimate.** A tree model gives the chance that the weather falls below the limit.
4. **Put the flights in order.** The dispatcher sees the highest chance first and decides.
5. **Suggest a backup.** The first choice is the nearest airport within 350 nautical miles whose own chance is at most 5%. When no airport is that good, it is the one with the lowest chance.

## The application
A visitor picks a day and a decision time and chooses how many flights may carry backup fuel. The page shows these flights with their chance, the reasons and the backup airports. A button shows what really happened.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/readme/app-still.webp">
  <img src="docs/readme/app.webp" width="100%" alt="A visitor changes the share of flights with backup fuel for San Diego and shows what happened to the flights.">
</picture>

| On a phone | The test results |
|---|---|
| <img src="site/media/phone.webp" width="260" alt="San Diego on a phone with its chance, its backup airports and what happened."> | <img src="site/media/record.webp" width="640" alt="The page with the test results and the comparison of the three methods."> |

A fixed rule chose the 30 saved days. Each month has the day with the most flagged flights and the middle day of the same ranking.

## Results
<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/readme/dots-still.webp">
  <img src="docs/readme/dots.webp" width="100%" alt="One hundred dots. With extra fuel for 1 of every 100 flights, about 65 of 100 such flights met bad weather. With extra fuel for 10 of every 100, about 28 did.">
</picture>

The model learned from January 2022 to June 2025. The test covers July 2025 to September 2026. The question, the pass rule and the methods were committed before the test ran. It holds 368,951 arrival times at 30 airports, and 16,803 of them went below the limit.

| Method | AUC | Bad arrival times found with 5 flags for every 100 |
|---|---:|---:|
| **This project** | 0.923 | 7,992 |
| A model that sees only the Weather Service guidance | 0.885 | 7,472 |
| Forecast only | 0.841 | 5,406 |

1. The project found 7.0% more bad arrival times than the guidance. The 95% interval runs from 5.4% to 8.8%. The pass rule asked for 5%, so the project passed.
2. In October 2026, a month that was kept apart, it found 7.5% more, with an interval from 2.7% to 14.7%.
3. 57% of the flagged arrival times met good weather. Extra fuel there was for nothing. Counted by flights, the share is 59%.
4. When the destination went bad, the first backup airport stayed above the limit 90.9% of the time. The same choice made with the guidance reached 88.0%, and the nearest airport reached 66.9%. The project's choice was 159 nautical miles away on average, and the nearest airport was 81.
5. The project covered more of the real diversions than the guidance, 1,434 against 1,288. This difference is not certain, because its interval runs from 38 fewer to 312 more.

[reports/results.json](reports/results.json) holds every number, and a test compares this page with it. The plan and the attempts before the test are in [specs/evaluation.md](specs/evaluation.md).

## Architecture
The [system diagram](#the-engineering-solution) is near the top of this page. The diagrams show the system as it was created on Google Cloud on 2026-12-30 (UTC). It was deleted on the same day after the replays. The web page holds only saved days. The source is [architecture/backup-airport-planner.drawio](architecture/backup-airport-planner.drawio).

### Who decides what
![Code applies the rule, the model gives chances, and the dispatcher and the captain decide about the fuel.](site/diagrams/decisions.webp)

### Sequence
![The order of the steps in one decision.](site/diagrams/sequence.webp)

<details><summary><b>Four more diagrams: one arrival time, data, access and delivery</b></summary>

![What can happen to one arrival time.](site/diagrams/states.webp)
![The path of the data.](site/diagrams/data.webp)
![A table of who can use each part.](site/diagrams/access.webp)
![The steps from the plan to publication.](site/diagrams/delivery.webp)
</details>

### Limits on cost and load
| Limit | Value |
|---|---|
| Each job | 1 processor, 2 GiB of memory, 10 minutes at most, 2 further attempts after a failure |
| Schedules | Collection every hour, decision every 3 hours |
| Cost | $0.73 is the high estimate for the whole test without Google's free amounts. The test stops if the use points above $2. |

## Failure and recovery
![Four problems, how each one is noticed, what the code does and what happened.](site/diagrams/failure.webp)

July 16, 2026 went through Google Cloud three times, with eight decisions each time. [specs/live-test.md](specs/live-test.md) holds the checks, which were written before the run.

| Check | What happened |
|---|---|
| Replay the normal day | All 1,468 expected answers were there, and every chance matched the local one. |
| Start every decision twice | The second starts added nothing, and all answers matched. |
| Remove one source and damage another | Two decisions gave no answer and saved the reason. The other six were saved. |
| Speed | The longest replay decision took 12 seconds. |
| Three days of real arrivals | I stopped this test on December 30, 2026, before its first counted decision, so there is no result. One scheduled decision during the warm-up saved 41 answers in less than 4 minutes. |

## Design decisions and what each one cost
| Decision | Reason | What it cost |
|---|---|---|
| Give no answer when a source is missing | A weak answer could look like a good one. | In the replay with faults, 375 of 1,468 arrival times had no answer. |
| Compare with the Weather Service guidance | Dispatchers can already read it. | The gain looks smaller than against the forecast alone. |
| Choose the backup by its own chance | The nearest airport often shares the weather. | The first choice is about twice as far away as the nearest airport. |
| Keep each raw file with the time it was received | Every answer can be built again and checked. | More storage than keeping only the facts |
| Decide every three hours | The model learned at these times. | A change between two decisions shows up later. |
| Replay saved days on the web page | It needs no server. | A visitor cannot open other days. |

## Delivery
| Step | Proof |
|---|---|
| Write the question and the pass rule | [specs/spec.md](specs/spec.md) and [specs/evaluation.md](specs/evaluation.md) |
| Build and test locally | [tests/](tests) and [reports/results.json](reports/results.json) |
| Replay a day on Google Cloud after the owner approved it | [live/create.sh](live/create.sh) and [reports/live.json](reports/live.json) |
| Run three live days | Stopped before the first counted decision. The plan and the stop are in [specs/live-test.md](specs/live-test.md) |
| Delete the cloud parts | [live/delete.sh](live/delete.sh). A listing afterwards showed that nothing was left |
| Tell the story | [site/](site) and [video/](video) |

## What did not work
1. **The first model was not good enough.** On the dates kept for choices it found only 3.6% more than the guidance, and the rule asks for 5%. It received more facts and larger trees. The guidance method received the same larger trees and its hourly values, and the rule stayed the same.
2. **Thunderstorms in Atlanta were missed.** On August 20, 2025, the project gave an 8% to 9% chance for the evening arrivals. Heavy rain took the visibility to 2.5 miles, and 46 of 139 flights diverted.
3. **The first live reader did not match the archive.** The archive rounds some temperatures and gives no speed for wind of variable direction. A comparison showed this before the first live start, and the reader now does the same.

## Known limits
1. The system has not been tested on several days of real arrivals. Only the replays of one past day are complete.
2. The limit is a limit for planning. Most flights still land when the weather is below it.
3. Dispatchers already add backup airports by judgment. That record is not public, so the project cannot say how often it would change a decision.
4. Wind, closed runways, storms on the route, aircraft type and airline minimums are not part of the answer.
5. A diversion can have other reasons than ceiling and visibility.
6. The public record holds no fuel data. The project has measured no fuel, money or delay saved.
7. The records hold no cargo flights, private flights or foreign airlines. No airline uses this project.

## Run it
The web page works with the saved replay days, and the story page needs no data.
```bash
python3 -m http.server 8795 --directory web
python3 -m http.server 8797 --directory site
```
To build everything again you need Python 3.11. Put the monthly on-time files of the US Bureau of Transportation Statistics into `data/raw` as `YYYYMM.zip`, and `airports.csv` of OurAirports into `data`. The weather download takes several hours, because the server allows few requests.
```bash
pip install -c constraints.txt -e ".[test]"
python -m backup_planner.sources
python -m backup_planner.cases
python -m backup_planner.flights
python -m backup_planner.evaluate test
python -m backup_planner.publish
python -m pytest
```
For the page tests you need Node.js 24. Run `npm install` and then `npm test`. To repeat the cloud test, follow [specs/live-test.md](specs/live-test.md). It creates resources in your own Google Cloud project.

| To check this | Open this |
|---|---|
| Rule, facts and outcomes | `src/backup_planner/cases.py` |
| The three methods and the test | `src/backup_planner/model.py`, `evaluate.py` |
| The choice of the backup airport | `src/backup_planner/backups.py` |
| The programs on Google Cloud | `src/backup_planner/live.py`, `live_sources.py`, `live/` |
| Story page, film and moving pictures | `site/`, `video/` |

## Credits
Flights: US Bureau of Transportation Statistics, Reporting Carrier On-Time Performance. Airport reports and forecasts: Iowa Environmental Mesonet and the Aviation Weather Center. Guidance: National Weather Service, LAMP. Airport positions: OurAirports. The film uses a stock voice from ElevenLabs. Its three short clips were made with Higgsfield and show no real airport or airline.

## License
Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
