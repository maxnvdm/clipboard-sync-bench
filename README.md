# clipboard-sync-bench

An experiment comparing clipboard sync tools across Linux, Windows and Android. It measures memory, CPU, sync speed, reliability, battery use and network traffic.

**Status:** setup. Nothing has been tested and there are no results yet. The benchmark scripts are still to be written.

## Questions

1. Can an existing tool give instant clipboard sync across all three platforms, and what does it cost to run?
2. How much do the implementation language and framework seem to affect memory use?

## What is here

| Path | Contents |
|---|---|
| [`METHOD.md`](METHOD.md) | Requirements, tests and how to run them fairly |
| [`CANDIDATES.md`](CANDIDATES.md) | Tools being compared, and what is still unknown about them |
| [`results/`](results/README.md) | Result format, template and published runs |
| [`REVIEW.md`](REVIEW.md) | What to check before merging a change |

## Run it yourself

1. Read `METHOD.md`, especially "Safety".
2. Copy `results/_template/` to `results/<date>-<tool>-<your-label>/`.
3. Fill in `environment.md`, then run the gate in `METHOD.md`.
4. If the tool passes, run the benchmarks and record them in `measurements.csv`.
5. Commit on a branch, then run `python3 scripts/check.py --since origin/main` **before you push**. It needs only Python and Git, and catches format errors and some private data, but not all.
6. Open a pull request with your results. Failed gates and odd results are welcome.

You don't need all three platforms. Record what you tested and mark the rest `not tested`.

## Licence

[MIT](LICENSE). The tools being tested have their own licences and are not included here.
