# Kaggle Lane Manager

By **Suraj Singh**. A small, dependency-free Python helper for managing a
handful of named private script-kernel "lanes" on **your own** Kaggle
account through the Kaggle API: push a lane, poll its status, fetch output,
and stop when done.

> Responsible use: use only your own account, respect Kaggle's terms,
> quotas, and rate limits, and stop sessions as soon as work finishes.
> This tool is for organising your own jobs — not for evading platform
> limits or using multiple accounts.

## Design

- **Placeholders only.** No usernames, kernel IDs, or keys are stored in
  this repo. Your username comes from `KAGGLE_USERNAME`; authentication is
  left to your own Kaggle API credentials in the environment
  (`KAGGLE_USERNAME` / `KAGGLE_KEY`, as used by the official Kaggle CLI).
- **Dry-run by default.** Commands print the request they would make.
  Pass `--execute` to actually call the API.
- **Slug rule.** Kernel slugs must be `<username>/<slug>`; a bare slug is
  rejected by the API.
- **Query-form status/output.** Status and output endpoints take
  `userName` and `kernelSlug` as query parameters.
- **Stop-when-done discipline.** Poll with a bounded timeout and treat
  terminal states (`complete`, `error`, `cancelAcknowledged`) as final;
  never leave accelerator sessions idle.

## Usage

```bash
export KAGGLE_USERNAME="<your-username>"
# KAGGLE_KEY is read from the environment only when --execute is used.

# Preview a lane push (no network call):
python3 -m src.lanes push --slug lane-1 --code-file examples/hello_lane.py

# Actually push, then poll status and fetch output:
python3 -m src.lanes push --slug lane-1 --code-file examples/hello_lane.py --execute
python3 -m src.lanes status --slug lane-1 --execute
python3 -m src.lanes output --slug lane-1 --execute
```

GPU lanes: add `--gpu` (requests a GPU machine shape; availability and
quota are decided by Kaggle).

## Tests

```bash
python3 -m unittest discover -s tests
```

Tests use a fake transport — no network and no credentials.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Licence

MIT — see [LICENSE](LICENSE).
