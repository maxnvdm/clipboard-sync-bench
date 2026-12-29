# Results

No runs have been published yet.

Each run has its own folder, `<YYYY-MM-DD>-<tool>-<label>`, copied from [`_template`](_template). Choose a label that does not identify you or your device, such as `linux-laptop-a`.

| File | Contents |
|---|---|
| `environment.md` | Versions, hardware, settings and gate results |
| `measurements.csv` | One row per measurement |
| `notes.md` | What broke, workarounds and surprises |

## `measurements.csv`

| Column | Meaning |
|---|---|
| `test` | Such as `memory_idle` or `round_trip_small_text` |
| `platform` | `linux`, `windows`, `android` or `server` |
| `run` | Run number, starting at 1 |
| `value` | The raw number, without a unit |
| `unit` | `MiB`, `ms`, `s`, `bytes`, `percent` or `count` |
| `metric` | How it was counted, such as `pss` or `private_working_set` |
| `notes` | Anything unusual. For speed tests, say whether the run was direct or relayed |

Record every run, including outliers. Do not replace raw values with an average.
