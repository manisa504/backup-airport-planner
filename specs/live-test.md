# Plan for the Google Cloud test

This plan was written before the test, and the pass rules stayed as they are here. Part 1 passed. The owner stopped the test before the first counted decision of part 2, so parts 2 and 3 have no result. See the last section.

## The questions
1. Does the system give the same answers in the cloud as on the test computer?
2. Can it answer for arrivals that have not happened yet, on time, for three days without help?

## The parts
| Part | Task |
|---|---|
| Cloud Scheduler, 2 schedules | Starts the collection every hour and the decision every three hours |
| Cloud Run, 2 jobs from one image | `collect` downloads the public files. `decide` builds the facts and gives the chances and the backup airports |
| Cloud Storage, 1 bucket | Keeps each file as it was received, with the time it was received |
| BigQuery, 1 dataset | Keeps the facts, the answers, the outcomes and a line for each run |
| Artifact Registry, 1 repository | Keeps the image |
| 2 service accounts | One runs the jobs and can use only this bucket and this dataset. One may only start the jobs |

The bucket and the dataset are private. There is no public address.

## Live sources
1. Airport reports and official forecasts come from the Aviation Weather Center API. It allows 100 requests a minute, and one collection needs about 7.
2. The guidance comes from the LAMP site of the National Weather Service. The run for a decision is posted about 80 minutes before the decision time.

These addresses were checked on December 29, 2026, with all 56 airports. The training data came from other archives of the same reports. The reader for the live files is new, and part 3 below tests it.

## Part 1: replay of a past day
The replay uses July 16, 2026, with eight decision times. The files enter the bucket with their original times.
1. A clean replay.
2. A replay in which every decision is started twice.
3. A replay in which the guidance is missing for one decision and one forecast file is damaged.

**Pass:** the clean replay gives every expected answer, and no chance differs from the local one by more than 0.000001. A second start adds no second answer. With a missing or damaged source, the system gives no answer for the cases concerned, records the reason, and still answers the others.

## Part 2: three days of real arrivals
The collection runs for 12 hours first, because the model also needs the forecast before the newest one. Then the system decides 24 times in 72 hours.

**Pass:** at least 23 of the 24 decisions are saved within 15 minutes of the decision time. Every saved answer is older than the arrival period that it covers. No answer changes after it is saved.

## Part 3: comparison with the archive
After the three days, the local program builds the same cases from the archives that were used for training.

**Pass:** at least 98% of the live cases also exist in the archive version, and for at least 98% of these the two chances differ by at most 0.02. Every larger difference is explained in the report.

## What the three days cannot show
At the rate of the locked test they give about 2,400 cases, and about 110 of them will be bad. That is too few to say again how good the model is. The report gives the counts next to the locked test and draws no new conclusion about accuracy.

## Cost
Prices are from the Google Cloud price pages on December 29, 2026, for us-central1.

| Part | Use, on the high side | Price without free amounts |
|---|---|---:|
| Cloud Run jobs, 1 CPU and 2 GiB | 15,000 seconds | $0.33 |
| Cloud Storage | 1 GB for 5 days and 2,000 operations | $0.02 |
| BigQuery | 1 GB stored and 0.05 TiB read | $0.32 |
| Artifact Registry | 1 GB for 5 days | $0.02 |
| Cloud Scheduler | 2 jobs for 5 days | $0.04 |
| **Total** | | **$0.73** |

The monthly free amounts of Google cover all of this if the account has not used them for other work. The likely charge is therefore $0. The limit for the test is $2. If the measured use points above that, the test stops.

## End of the test
`live/delete.sh` removes everything on the list above, and a listing afterwards must show that nothing is left. The results are copied to `reports/live.json` first. The three days need about 3.5 days of cloud time, and the computer can be off during them. The Google sign-in may have expired by then, and the owner may have to sign in again before the deletion.

## Fixed before the first live decision that counts
1. The collection started on December 30, 2026 at 02:00 UTC. The 24 decisions that count run from December 30 at 15:00 UTC to January 2, 2027 at 12:00 UTC. The schedule also runs before and after them. The later runs only add outcomes.
2. The live reader was compared with the archive on two days of reports from all 56 airports and on 51 forecasts. The first comparison showed two habits of the archive, whole degrees and no speed for a wind of variable direction. The reader now copies both.
3. A decision needs a readable forecast file from the last 65 minutes. Without one, a newer forecast could exist and the system would not know it.
4. With one damaged forecast file, later decisions still answer. Their chances can differ a little from the clean replay, because the forecast before the newest one is then an older one.
5. The role that starts BigQuery work belongs to the whole project. It gives no access to other data.

## How the test ended
1. The owner stopped the test on December 30, 2026 at about 03:05 UTC. The first counted decision was planned for 15:00 UTC.
2. Two live decisions ran during the warm-up. The one for 00:00 UTC gave no answer. The schedule started the one for 03:00 UTC, which saved 41 answers in less than 4 minutes. A usual winter decision has about 180 cases. The likely reason for the low number is that the collection had just begun and most current forecasts were older than it. This was not proven.
3. `live/delete.sh` removed every part. The Cloud Scheduler API was switched off again. A listing afterwards was the same as the listing before the test.
4. Part 1 stands. The project makes no claim about parts 2 and 3.
