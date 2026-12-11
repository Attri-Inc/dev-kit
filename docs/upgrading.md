# Upgrading the Kit

There is no upgrade. The kit tracks `main` — every push to the kit's main
branch is live for every consumer on their next CI run.

## Pinning strategy

Reference the kit as `@main`:

```yaml
uses: Attri-Inc/dev-kit/.github/workflows/gate.yml@main
```

There are no version tags. To control when you take changes, pin a commit SHA
instead of `@main`. A SHA pin freezes `gate.yml` and the per-language
workflows, but **not** the composite actions — `gate.yml` always loads those
from `@main`. To freeze everything, fork the kit and point at your fork. See
[SECURITY.md](../SECURITY.md#using-the-kit-safely).

## When the kit changes

1. A contributor opens a PR against the kit.
2. The kit's own gate runs on the PR (the kit dogfoods itself).
3. A code owner reviews and approves.
4. The PR merges to main.
5. **Every consumer on `@main` picks up the change on their next push.**

## Testing a kit branch before it merges

`gate.yml` loads the composite actions by full reference
(`Attri-Inc/dev-kit/.github/actions/<name>@main`), so a branch that changes an
action still runs main's copy — in the kit's own PR checks too. To test a
branch for real:

1. On the branch, run `scripts/set-kit-ref.sh <branch>` and commit the result.
2. Point one or two consumer wrappers at `gate.yml@<branch>` and open PRs there.
3. Before merging, run `scripts/set-kit-ref.sh main` and commit again.

## Branch protection is the safety net

Because every kit merge reaches every consumer at once, the protection on the
kit's `main` branch is load-bearing:

- Code owner approval required
- All gate checks must pass (the kit running against itself)
- No force pushes, no deletions
- Strict status checks (branch must be up-to-date with main)

If you wouldn't ship a change to every consumer the moment you press merge,
don't press merge.

## Breaking changes

A breaking change (removed input, changed default that fails more builds) is
called out with a `BREAKING CHANGE:` footer in the commit and a migration note
in this file, under a dated heading.

## Rollback

If a bad merge lands on main:

1. Revert the merge in the kit (`git revert -m 1 <merge-sha>`) → push as a hotfix PR.
2. Once the revert merges, all consumers pick up the revert on their next CI run.
3. Investigate the root cause in a follow-up.

If the revert isn't fast enough, a consumer can temporarily pin `gate.yml` to
the last known-good commit SHA (with the composite-action limit above).

## Reporting a regression

If a kit change breaks your repo:
1. Pin temporarily to the last known-good commit SHA.
2. Open an issue on `Attri-Inc/dev-kit` with:
   - The kit commit SHA your run used
   - A job log link from the failing run, if your repo is public
   - A minimal reproduction
3. We'll revert or hotfix on main.

## Migration notes

### 2026-12-11 — faster language jobs, and checks that now really run

Some repos will see findings they did not see before:

- **`exception-swallow` finds handlers that span several lines**, such as
  `except Exception:` with `pass` on the next line. It blocks, as the one-line
  form always did. If the empty handler is right, put a comment inside it that
  says why. The word `author` no longer counts as an auth bypass.
- **commitlint and markdownlint now run in every repo.** In most repos they
  could not find their config. Both stay advisory. To use your own rules, add
  `.github/commitlint.config.mjs` or `.github/.markdownlint.json`.
- **The npm dependency checks read only dependency tables.** A new
  `package.json` script can no longer block a PR as an unknown package, and
  names with a dot (`socket.io`) are now checked.

Faster:

- **ESLint and tsc run at the same time**, in one step named
  `Lint (ESLint) + type check (tsc)`.
- **No GitHub package cache for npm/yarn/pnpm on self-hosted runners.** There
  it took longer than the download it replaced. GitHub-hosted runners keep it.
- **pip-audit is skipped on a PR that changes no dependency file**, when
  `vuln-delta-only` is on (the default). Such a PR cannot add a vulnerability.
  Nightly and push runs still audit.

Every job now has a time limit: 60 minutes for language, Docker and
attestation jobs, 30 for `Checks`, 10 to 15 for the rest.

### 2026-11-19 — choose which branches get the full secret scan

- **New input `secret-scan-full-branches`.** A comma-separated list of base
  branches (glob patterns such as `release/*` work). A PR into a listed branch
  scans every file with detect-secrets. A PR into any other branch scans only
  the files it adds or changes. Push and nightly runs always scan every file.
- **The default is `main,master,prod,production,release,release/*`**: the same
  branches as the `main` tier, so nothing changes unless you set it. The scope
  now follows the PR's base branch, not the `tier` input.
- `'*'` makes every PR scan every file. `''` makes every PR scan only its
  changed files. trufflehog is unchanged.

  ```yaml
  with:
    secret-scan-full-branches: 'main,qa'
  ```

### 2026-11-19 — less cache traffic, narrower dev/qa secret scan

- **detect-secrets on a `dev`/`qa`-tier PR scans only the files the PR adds or
  changes.** A new secret can only arrive in those. A `main`-tier PR
  (main/master/prod/production/release) and every non-PR run (push, nightly)
  still scan every file. trufflehog is unchanged.
- **The trufflehog binary is restored from cache only when trufflehog runs**
  (not at `dev` tier with a baseline).
- **Docker image scan runs the Trivy binary**, not `trivy-action`. The action
  installed its own Trivy and moved a ~1 GB DB cache to and from GitHub on
  every run. `trivy-skip-db-update` keeps its meaning.
- **PRs only read the Docker layer cache.** Pushes and the nightly run write it.
- **The Terraform IaC scan no longer restores the Trivy DB cache**: `trivy
  config` does not use the vulnerability DB.

### 2026-11-18 — fewer jobs, less waiting

On a self-hosted pool each job waits for a free runner, and that wait was most
of a gate run. The gate now starts ~4 jobs per PR instead of ~13–20. No check
was removed.

- **Job names changed.** The quick checks are steps of one `Checks` job; each
  language is one job (e.g. `Python / Lint, types, security, tests (<runner>)`).
  `Gate passed` keeps its name. If branch protection requires any other job
  name, switch it to `Gate passed`.
- **`detect` runs on GitHub-hosted** and absorbed `preflight` (same one billed
  minute).
- **`test-os` defaults to the resolved `runner`.** Tests used to go to
  GitHub-hosted `ubuntu-latest` even when `runner` was self-hosted. A wrapper
  that passes `test-os: '["ubuntu-latest"]'` explicitly keeps the old behavior.
- **Build, SBOM and Sigstore are one `attestation` job** (same steps, no
  artifact hand-off between jobs).
- **The examples schedule the nightly run at 21:47 UTC (03:17 IST)** instead
  of 07:17 UTC, which fell in Indian working hours. An existing wrapper keeps
  its own `cron:` until you change it.
- **`_ai-verification.yml` is gone**; its checks are steps of `Checks`.
- **Base-branch fetches run only when the base is missing.** A `--depth`
  fetch into the full clone used to cut its history for every later step in
  the same job.
- **Python installs use uv** (`uv pip install`), and the kit's own tools run
  through `uvx`.
