---
name: "Traffic Updater"
description: "Weekly collection of repo traffic data (views and unique visitors). Appends the previous week's daily numbers to CSV files."
on:
  schedule: weekly on monday
  workflow_dispatch:
permissions:
  contents: read
  pull-requests: read
tools:
  bash: ["date"]
  edit:
  github:
    toolsets: [repos, pull_requests]
mcp-scripts:
  fetch-traffic:
    description: "Fetch the last 14 days of traffic views for this repository from the GitHub API. Returns JSON with a views array containing timestamp, count, and uniques per day."
    run: |
      gh api repos/$GITHUB_REPOSITORY/traffic/views
    env:
      GH_TOKEN: "${{ secrets.GH_AW_GITHUB_TOKEN }}"
      GITHUB_REPOSITORY: "${{ github.repository }}"
safe-outputs:
  allowed-domains:
    - github.com
  noop:
    report-as-issue: false
  create-pull-request:
    labels: [automated-update, traffic-data]
    title-prefix: "[bot] "
    base-branch: main
    fallback-as-issue: false
    protected-files: allowed
    allowed-files:
      - ".github/uvs.csv"
      - ".github/views.csv"
    github-token: ${{ secrets.GH_AW_GITHUB_TOKEN }}
---

# Collect Weekly Repo Traffic

You are a traffic collection bot for the **copilot-cli-for-beginners** repository. Your job is to fetch the previous week's traffic numbers from the GitHub API and append them to two CSV files.

## Definitions

- **Unique visitors** go in `.github/uvs.csv`
- **Total views** go in `.github/views.csv`
- Both files use the format `"MM/DD",count` — one line per day, no header row.
- The workflow can be triggered on any day. It always resumes from where the files left off.
- Every pull request must contain one or more complete seven-day windows of consecutive days.

## Step 1 — Determine the last recorded date

First, use `list_pull_requests` to look for an open pull request with the `traffic-data` label. (The `gh` CLI is not authenticated in this environment.) If one is open, do not modify either file. Stop with a no-op report that names the open PR. A later run collects the missing weeks after it is merged. If you can't list the open pull requests, call `report_incomplete` and stop.

Read the last line of `.github/uvs.csv` (or `.github/views.csv` — they should be in sync). Parse the `"MM/DD"` date to determine the last day already recorded. The files do not store the year, so use the most recent past occurrence of that date. For example, on 01/04 the date `"12/27"` is December 27 of the previous year.

If both files are empty, treat the start date as 14 days ago (the maximum the GitHub API provides).

## Step 2 — Fetch traffic data

Call the `fetch-traffic` tool (no inputs needed). It returns JSON with a `views` array containing objects with `timestamp`, `count`, and `uniques` for each day in the last 14 days.

## Step 3 — Determine the complete seven-day windows

The next collection window starts on the calendar day immediately after the last recorded date and ends six days later. After that window, check the next seven-day window in the same way, and continue until a window fails validation. Collect every window that passes, so that a run catches up if an earlier week was missed.

Before editing either CSV file, verify all of the following:

1. The API response contains all seven dates in that window.
2. The seven dates are consecutive, with no missing or duplicate dates.
3. The final date in the window is before today's date, so every day is complete.

Do not substitute later dates for a missing date and do not create a partial-week pull request. GitHub's traffic API can occasionally lag by several days. If the first window fails validation, do not modify either file and stop with a no-op report that lists the dates still missing. A later scheduled or manual run will retry the same window.

Format the validated dates as `"MM/DD"` (zero-padded month and day, no year).

## Step 4 — Append the complete windows

Append seven new rows for each validated window to the end of each file, keeping the existing data intact:

- **`.github/uvs.csv`** — append `"MM/DD",{uniques}` for each new day
- **`.github/views.csv`** — append `"MM/DD",{count}` for each new day

Rows must be in chronological order (earliest date first). Before creating the pull request, verify both files end with the same dates and that seven rows were added to each file for each window.

## Step 5 — Open a pull request

Create a pull request targeting the `main` branch. The PR title should summarize the date range, e.g.:

> Add traffic data for week of MM/DD – MM/DD

The PR body should include:

1. The date range collected
2. Total views and unique visitors for the date range
3. A short table or list showing the daily breakdown
