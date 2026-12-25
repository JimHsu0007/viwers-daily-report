# External daily trigger

Keep the existing GitHub schedule enabled until an external dispatch has been verified.
The target delivery time is approximately 09:05 Asia/Taipei; Actions runner availability
and downstream APIs can still delay delivery.

## Google Cloud Scheduler

- Project: choose a project with active billing and available free Scheduler quota.
- Name: viwers-daily-report
- Frequency: `5 9 * * *`
- Time zone: `Asia/Taipei`
- Target: HTTP
- URL: `https://api.github.com/repos/JimHsu0007/viwers-daily-report/actions/workflows/daily.yml/dispatches`
- Method: POST
- Auth: none (the custom Authorization header authenticates to GitHub).
- Headers:
  - `Authorization: Bearer <fine-grained GitHub token>`
  - `Accept: application/vnd.github+json`
  - `Content-Type: application/json`
- Body: `{"ref":"main"}`
- Retry count: 0 initially; verify the initial request and workflow before adding retries.

The GitHub token should select only this repository and grant Actions: write.
Do not put its value in repository files, issues, screenshots, or chat.
Record its expiry privately and rotate it before expiry. Scheduler job editors can
access its configured HTTP headers, so limit project access appropriately.

A successful dispatch confirms GitHub accepted the trigger, not that LINE received
the report. Verify the corresponding workflow run and recipient delivery.
After verification, remove only the `schedule` section from daily.yml; keep
`workflow_dispatch` for Scheduler and manual recovery.

## Duplicate prevention

The workflow serializes executions without cancelling an in-progress report,
and checks out current main after obtaining the lock.
A successful LINE push saves the report date to daily_metrics.json. Subsequent
runs for that report date skip API calls and sending.

This is not a transactional exactly-once guarantee: a push that succeeds before
a crash or a failed snapshot commit may be sent again. Check LINE before manually
retrying an ambiguous failure. The sender uses the Taiwan date at execution time,
so a run delayed beyond midnight can refer to a different reporting day.

## Local verification

Install requirements.txt, then run:

```sh
python -m unittest -v test_daily_report
```

Tests mock all report APIs and LINE sending.
