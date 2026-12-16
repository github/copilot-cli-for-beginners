---
name: "Traffic Updater"
description: "Weekly collection of repo traffic data (views and unique visitors). Appends each complete week of daily numbers that is not yet on main to CSV files."
on:
  schedule: weekly on monday
  workflow_dispatch:
permissions:
  contents: read
  pull-requests: read
tools:
  bash: ["date", "expr"]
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
  close-pull-request:
    target: "*"
    required-labels: [traffic-data]
    required-title-prefix: "[bot] "
    max: 3
---

# Collect Weekly Repo Traffic

You are a traffic collection bot for the **copilot-cli-for-beginners** repository. Your job is to fetch traffic numbers from the GitHub API and append every complete week that is not yet on `main` to two CSV files.

## Definitions

- **Unique visitors** go in `.github/uvs.csv`
- **Total views** go in `.github/views.csv`
- Both files use the format `"MM/DD",count` — one line per day, no header row.
- The workflow can be triggered on any day. It always resumes from where the files on `main` left off.
- A **window** is seven consecutive days. The first window starts on the day after the last recorded date. Each later window starts on the day after the previous window ends.
- Every pull request must contain one or more complete windows, in chronological order, with no missing or duplicate dates.
- An **open traffic PR** is an open pull request in this repository that targets `main`, has the `traffic-data` label, and has a title that starts with `[bot] `.
- The GitHub traffic API keeps only the last 14 days. A day is **expired** if it is before today minus 14 days (UTC). Data for expired days can only come from the CSV files or from an open traffic PR.

## Step 1 — Determine the last recorded date

This workflow must run on `main`. Run `git branch --show-current`. If the result is not `main`, do not modify any files. Call `report_incomplete`, say which branch was checked out, and stop.

Read the last line of `.github/uvs.csv` and `.github/views.csv`. Both files must end with the same date. If they do not, call `report_incomplete` and stop. Parse the `"MM/DD"` date to determine the last day already recorded.

The files do not store the year. Get today's date with `date -u +%F`. The last recorded date is the most recent `MM/DD` that is not after today. For example, if today is 01/05 and the last row is `"12/27"`, the date is December 27 of the previous year. Windows can continue past December 31 into January.

If both files are empty, treat the start date as 14 days ago (the maximum the GitHub API provides).

## Step 2 — Check for open traffic PRs

Use `list_pull_requests` (state `open`, base `main`) to find the open traffic PRs. Read all pages of results. Do not use the `gh` CLI, because it is not authenticated in this environment.

For each open traffic PR, read `.github/uvs.csv` and `.github/views.csv` from the PR's head branch with `get_file_contents` (set `ref` to the head branch). Keep only the rows with dates after the last recorded date on `main`. These are the **pending rows** of that PR.

- If an open traffic PR has no rows after the last recorded date on `main`, it is out of date, because its data is already on `main`. Close it with `close_pull_request` (without `depends-on`) and a comment such as "Closed because main already has these dates."
- If two open traffic PRs have different values for the same date, do not modify the files and do not close or create a pull request. Call `report_incomplete`, list the conflicting dates and PRs, and stop.
- If you can't list the open pull requests or read their files, do not modify the files and do not create a pull request. Call `report_incomplete`, explain what failed, and stop.

## Step 3 — Fetch traffic data

Call the `fetch-traffic` tool (no inputs needed). It returns JSON with a `views` array containing objects with `timestamp`, `count`, and `uniques` for each day in the last 14 days. If the tool fails, call `report_incomplete` with the error and stop.

## Step 4 — Find the complete windows

Find the values for each day, starting on the day after the last recorded date:

- If the day is in the pending rows, use the pending values without changes.
- Otherwise, use the API values for that day.

A window is complete when all of the following are true:

1. All seven dates in the window have values for both files.
2. The seven dates are consecutive, with no missing or duplicate dates.
3. The final date in the window is before today's date, so every day is complete.

Check the first window, then the next window, and so on. Stop at the first window that is not complete. Do not substitute later dates for a missing date and do not add a partial window.

Then examine the first window that is not complete. Ignore its days that are today or later, because they are not complete yet. For each other day that has no values:

- If the day is expired, the API no longer has it and a later run can't get it. Call `report_incomplete` and list the expired missing dates, so that a maintainer can restore them. Do this even if you also create a pull request for complete windows in Step 6.
- If the day is not expired, the API is late (GitHub's traffic API can lag by several days). A later scheduled or manual run will retry.

If there are no complete windows, do not modify either file and stop. If you did not call `report_incomplete` or `close_pull_request`, call `noop` with a report that lists the missing dates before you stop.

An open traffic PR is **up to date** if all of the following are true:

- Its first pending date is the day after the last recorded date on `main`.
- Its pending rows contain all of the complete windows, and no other rows.
- GitHub reports that the PR is mergeable (read it with `pull_request_read` or `get_pull_request`). If GitHub reports the mergeable state as unknown (`null`), read the PR again. If it is still unknown, treat the PR as up to date. A later run will check it again.

If an open traffic PR is up to date, do not modify either file and do not create a pull request. If more than one open traffic PR is up to date, keep the PR with the lowest number and close the others with `close_pull_request` (without `depends-on`). Then stop. If you did not call another safe-output tool, call `noop` before you stop.

Format all dates as `"MM/DD"` (zero-padded month and day, no year).

## Step 5 — Append the complete windows

Append the rows for all complete windows to the end of each file, keeping the existing data intact:

- **`.github/uvs.csv`** — append `"MM/DD",{uniques}` for each new day
- **`.github/views.csv`** — append `"MM/DD",{count}` for each new day

Rows must be in chronological order (earliest date first). Before creating the pull request, verify all of the following:

- Both files end with the same dates.
- Each file has exactly seven new rows for each complete window.
- The first new date is the day after the last recorded date on `main`.

## Step 6 — Open a pull request and close superseded PRs

Create a pull request targeting the `main` branch. The PR title should summarize the full date range, e.g.:

> Add traffic data for MM/DD – MM/DD

The PR body should include:

1. The date range collected
2. Total views and the sum of daily unique visitors for the full range, and for each week if there is more than one window. Calculate each total with `expr` from the rows you appended, for example `expr 339 + 329 + 384 + 449 + 382 + 225 + 206`. Do not add the numbers yourself.
3. A short table or list showing the daily breakdown
4. The numbers of the open traffic PRs that this pull request supersedes, if any

Then use `close_pull_request` to close each open traffic PR whose pending rows are all in the new pull request. Set `depends-on` to the `output_id` that `create_pull_request` returned, so that a PR is closed only after the new pull request is created. Use a comment such as: "Superseded by a newer traffic data PR that includes these dates. Reopen this PR only if main does not have these dates and no open traffic data PR has them."
