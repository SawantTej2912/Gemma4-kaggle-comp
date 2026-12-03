
> **Superseded — not used by `experiments/fair_eval/fair_eval.py`.** The evaluation now reuses the
> 4 test-helper wheels embedded in `notebooks/group4_kaggle_5task_dryrun.ipynb` (verified
> against the SHA-256 values in `manifest.json` below) plus Starlette 0.x / AnyIO 4.x from the
> competition wheels, and injects nothing else. Only `manifest.json` is still read, for those
> 4 hashes. Do not build this bundle for the fair evaluation. Known inconsistency kept as
> history: `requirements.lock` pins typing-extensions 4.16.0 while the old notebook
> `notebooks/selfcheck_fair_eval.ipynb` required 4.15.0.

This directory defines the offline test dependencies used equally by
`phase2_fast_v3` and `phase2_selfcheck_v1`. It contains no task patches or
repository answers.

The bundle is **not complete** until `download_bundle.sh` succeeds with Internet
access under CPython 3.13 and `verified_inventory.json` reports
`"complete": true`. No wheel files are currently committed here.

To build it later in an Internet-enabled environment:

```bash
PYTHON_BIN=python3.13 bash experiments/fair_eval/dependency_bundle/download_bundle.sh
```

The script downloads binary wheels without installing them, validates every
wheel tag, filename, version, internal METADATA record, known checksum, and
active dependency, then writes all final SHA-256 checksums to
`verified_inventory.json`.

Upload the resulting `wheels/` directory as a private or team Kaggle Dataset.
Attach that Dataset to the evaluation notebook. Do not include `.git`, API
credentials, task patches, or unrelated repository files.

Why these packages are present:

- The original team notebook embeds Asttokens, dirty-equals, executing, and
  inline-snapshot because the FastAPI verification environment otherwise lacks
  test helpers.
- Inline-snapshot requires Asttokens, executing, pytest, Rich, and
  typing-extensions.
- Starlette 0.52.1 avoids the older `on_startup` compatibility mismatch seen in
  the canonical dry run and requires AnyIO.
- The remaining entries are the active CPython 3.13 runtime dependencies of
  AnyIO, pytest, and Rich.
