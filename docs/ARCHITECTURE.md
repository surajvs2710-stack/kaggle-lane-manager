# Architecture

```
CLI (dry-run by default)
  -> payload/path builders (pure functions, unit-tested)
  -> KaggleClient (injectable transport)
       -> Kaggle API /kernels/push | /kernels/status | /kernels/output
```

## Invariants

- Slugs are always `<username>/<slug>`; foreign owners are rejected locally.
- Kernels are private, internet-disabled, and time-bounded by default.
- Status/output use the query-parameter form (`userName`, `kernelSlug`).
- Polling is bounded; terminal states end the wait. Sessions are stopped
  promptly — idle accelerator time wastes quota.
- Credentials exist only in the caller's environment; nothing secret is
  written to disk or logs by this tool.
