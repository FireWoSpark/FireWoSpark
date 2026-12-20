# GitHub profile automation research

Date: 2026-12-20
Account: [FireWoSpark](https://github.com/FireWoSpark) (display name: innate)
Reference: [vinimlo/galaxy-profile](https://github.com/vinimlo/galaxy-profile)

## Goal

Build a galaxy-profile style GitHub profile README, then keep it updated automatically for:

- commits
- releases
- pull requests
- project / repo status
- personal writing
- personal website updates

## Current account snapshot

| Item | Status |
| --- | --- |
| Profile repo `FireWoSpark/FireWoSpark` | Exists, empty (no commits, no README) |
| Public repos | `solve-it`, `innate-motion`, `FireWoSpark` |
| Authored PRs | 0 |
| Open PRs on owned repos | 4 Dependabot PRs on `innate-motion` |
| Published releases | `innate-motion` `v4.40.24` (2026-12-18). Draft `v4.40.25` exists |
| Recent commits | `solve-it` `630e59a` init project; `innate-motion` `c520f92` Initial commit |
| Contribution calendar | 6 contributions, 2 commit contributions |
| Personal website | GitHub profile `blog` is empty. `https://firewospark.github.io` returns 404. No Pages site on the three repos |
| Writing feed | None found |

`innate-motion` REST `open_issues_count` is 4 because GitHub counts pull requests as issues. Those four items are Dependabot PRs, not user-authored PRs.

## What galaxy-profile already automates

galaxy-profile is a Python generator. It reads public repositories and the contribution calendar, then writes SVG cards:

- galaxy header: one star per public repo, brightness from stars, recency from last push
- contribution light curve
- language spectrum
- featured projects

Its GitHub Action (`.github/workflows/generate-profile.yml`) runs:

- every 12 hours (`cron: "0 */12 * * *"`)
- on push when `config.yml` or `generator/**` change
- manually via `workflow_dispatch`

It commits generated files under `assets/generated/` with `[skip ci]`. With a token it uses one GraphQL query. Without a token it falls back to REST and drops the contribution calendar.

License: GPL-3.0. Using it as the visual base means the profile repo that vendors or forks the generator should stay GPL-3.0.

### Coverage gap

| Requested signal | galaxy-profile today | Needed addition |
| --- | --- | --- |
| Commits | Year contribution count and weekly curve. Last-push recency on each star | Recent commit list: repo, SHA, message, date |
| Releases | Not shown | Latest published releases across owned repos. Skip drafts and prereleases |
| PRs | Total PR count only | Recent authored PRs, plus open PRs on owned repos |
| Project / repo status | Star brightness, last push, dormant ring after one year | Status table: last push, latest release, open PRs/issues, archived, default branch |
| Personal writing | Not shown | RSS/Atom list in a README marker block |
| Personal website | Config has a website URL, but it is not drawn | Link plus last published update from the site feed or deploy event |

## Data sources that work

Prefer GitHub GraphQL with the workflow `GITHUB_TOKEN`. One query can return repositories, nested releases, default-branch commit history, archive flags, and contribution totals.

Useful fields:

- Commits: `repository.defaultBranchRef.target.history`
- Releases: `repository.releases` with `isDraft` / `isPrerelease` filters
- Authored PRs: `user.pullRequests` or `search(query: "is:pr author:FireWoSpark")`
- Repo PRs: `repository.pullRequests(states: OPEN)`
- Repo status: `pushedAt`, `isArchived`, `latestRelease`, `issues.totalCount`, `pullRequests.totalCount`
- Contributions: `contributionsCollection.contributionCalendar`

Avoid the public Events API as the primary source. Since 2025 those payloads are trimmed: no commit counts, no PR titles, no merge flag.

`GITHUB_TOKEN` in the profile repo can read public data and push README/SVG updates. Private repo activity needs a PAT with `repo` scope stored as a secret.

Writing and website updates need a feed URL. The usual pattern is:

1. Put `<!-- WRITING:START -->` / `<!-- WRITING:END -->` in `README.md`
2. Fetch RSS/Atom on a schedule
3. Replace only the marker block
4. Commit if the list changed

Ready-made actions: `gautamkrishnar/blog-post-workflow`, `nickatnight/rss-readme-action`. A small local script with `feedparser` is enough and keeps the pipeline in one workflow.

For near-real-time website updates, the site deploy job can POST `repository_dispatch` to `FireWoSpark/FireWoSpark`. Keep the cron as a backup because deploy hooks can fail.

## Recommended automation loop

Use one profile repo: `FireWoSpark/FireWoSpark`.

One workflow, `update-profile.yml`:

1. Generate galaxy SVGs from live GitHub data
2. Rewrite README marker sections for commits, releases, PRs, repo status, writing, and website
3. Commit only when files changed

Triggers:

- `schedule`: every 6 hours, offset from the top of the hour
- `workflow_dispatch`: manual run
- `push`: when config, generator, or updater scripts change
- `repository_dispatch`: `repo-activity`, `writing-published`, `site-published`

Optional notify workflows in `solve-it` and `innate-motion`:

- on push to default branch
- on published release
- on pull request opened/closed/merged

Those jobs send `repository_dispatch` to the profile repo so the README refreshes without waiting for cron.

Keep `[skip ci]` on bot commits. Public scheduled workflows disable after 60 days with no repo activity; the bot commits keep the schedule alive. GitHub may delay cron under load, so event dispatch is the faster path.

## README layout

Keep galaxy images at the top, then live Markdown sections:

1. Galaxy SVGs (`<picture>` for dark/light/mobile)
2. Short intro from the current profile README
3. Repo status table
4. Recent commits
5. Latest releases
6. Pull requests
7. Writing
8. Website

Marker comments keep hand-written intro text safe. The updater rewrites only the marked blocks.

## Blockers before a full automatic profile

1. `FireWoSpark/FireWoSpark` is empty and needs the first commit.
2. No personal website URL is published on the GitHub profile.
3. No writing RSS/Atom feed exists yet.
4. galaxy-profile's default Action still runs `--demo`. A real profile must run `profile generate` or `readme generate` with `username: FireWoSpark`.

Until a site and feed exist, the writing and website sections can render a short "not published yet" line and start filling automatically once `config.yml` gets the URLs.

## Suggested build order

1. Initialize `FireWoSpark/FireWoSpark` from galaxy-profile, with real `config.yml` for this account.
2. Add a GraphQL updater for commits, releases, PRs, and repo status.
3. Add writing/website marker sections, wired to config URLs.
4. Add the combined Action, then notify workflows on the other repos.
5. Publish the profile and trigger the first workflow run.

## Sources

- https://github.com/vinimlo/galaxy-profile
- https://github.com/vinimlo/galaxy-profile/blob/main/.github/workflows/generate-profile.yml
- https://docs.github.com/en/graphql/reference/users
- https://docs.github.com/en/actions/using-workflows/events-that-trigger-workflows#schedule
- https://github.com/gautamkrishnar/blog-post-workflow
- https://github.com/jamesgeorge007/github-activity-readme
- https://github.com/sh4wty1/readme-pulse
