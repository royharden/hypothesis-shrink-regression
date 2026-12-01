# Hypothesis shrink-order regression

This Python study checks which minimal examples Hypothesis returns for synthetic
strategies. It covers sample order, integer magnitude, filters, mapped values,
list uniqueness, and clean handling of a search with no satisfiable examples.

## Run

Create and activate a virtual environment with Python 3.11 or later, then run:

```sh
python -m pip install -r requirements.txt
python -B -m unittest -v
python -B shrink_regression.py
python -B shrink_regression.py --no-shrink
```

The standard run passes all nine checks. The negative control disables the
shrink phase. It reports two expected failures and exits with status 1. The
tests disable Hypothesis's example database and use deterministic settings.

## Dependency provenance

[Hypothesis 6.170.14](https://pypi.org/project/hypothesis/6.170.14/) corresponds
to upstream tag [v6.170.14](https://github.com/HypothesisWorks/hypothesis/tree/v6.170.14)
and source commit [255a880b2f62](https://github.com/HypothesisWorks/hypothesis/commit/255a880b2f626852a139934e7893479039db7d1e).
The runner checks the installed version and the SHA-256 of its Python
`core.py` file. For an additional comparison against local source, set
`UPSTREAM_ROOT` to the `hypothesis/` directory of a checkout at that commit.

Hypothesis is MPL-2.0 and sortedcontainers is Apache-2.0. Their original
notices are in [third_party/](third_party/).
