"""Check the minimal examples produced by Hypothesis strategies.

The cases cover sample order, integer magnitude, filtering, mapped values,
list uniqueness, and a search with no satisfiable examples. The negative
control disables the shrink phase and reruns the same expectations.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import sys


PIN = "255a880b2f626852a139934e7893479039db7d1e"
HYPOTHESIS_VERSION = "6.170.14"
CORE_SHA256 = "196e115d5d81685cbc9db9f884774aaf37008800c799371d7dafbdef2bfbda7e"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def assert_pinned_import(package_root: Path | None) -> None:
    import hypothesis

    if hypothesis.__version__ != HYPOTHESIS_VERSION:
        raise SystemExit(f"expected Hypothesis {HYPOTHESIS_VERSION}; got {hypothesis.__version__}")

    installed_core = Path(hypothesis.__file__).resolve().with_name("core.py")
    if not installed_core.is_file() or _sha256(installed_core) != CORE_SHA256:
        raise SystemExit("installed core.py differs from the pinned source")

    if package_root is not None:
        source_core = package_root / "src" / "hypothesis" / "core.py"
        if not source_core.is_file() or _sha256(source_core) != CORE_SHA256:
            raise SystemExit("UPSTREAM_ROOT core.py differs from the pinned source")


def _bound_settings(*, shrink: bool):
    from hypothesis import HealthCheck, Phase, settings

    # explain requires shrink. The negative control drops both, so a failing
    # example stays at the first generated value.
    phases = (
        (
            Phase.explicit,
            Phase.reuse,
            Phase.generate,
            Phase.target,
            Phase.shrink,
            Phase.explain,
        )
        if shrink
        else (Phase.explicit, Phase.reuse, Phase.generate, Phase.target)
    )
    return settings(
        max_examples=200,
        database=None,
        deadline=None,
        derandomize=True,
        phases=phases,
        suppress_health_check=list(HealthCheck),
    )


def _minimal(strategy, predicate, *, shrink: bool):
    from hypothesis import find

    return find(strategy, predicate, settings=_bound_settings(shrink=shrink))


def _clean_or_value(strategy, *, shrink: bool) -> str:
    from hypothesis.errors import NoSuchExample, Unsatisfiable

    try:
        produced = _minimal(strategy, lambda _value: True, shrink=shrink)
    except (NoSuchExample, Unsatisfiable):
        return "clean-unsatisfiable"
    except Exception as exc:
        return f"internal:{type(exc).__name__}"
    return f"produced:{produced!r}"


def evaluate(*, shrink: bool) -> tuple[bool, str]:
    from hypothesis import strategies as st

    upstream_root = os.environ.get("UPSTREAM_ROOT")
    assert_pinned_import(Path(upstream_root) if upstream_root else None)
    lines = [
        f"pin {PIN}",
        f"hypothesis {HYPOTHESIS_VERSION} core={CORE_SHA256}",
        f"shrink_phase={'on' if shrink else 'off'}",
    ]

    # Earlier element wins, even though 10 is larger than 1.
    index_order = _minimal(st.sampled_from([10, 1]), lambda value: True, shrink=shrink)
    # The reversed list shrinks the other way. Magnitude is not the order.
    reversed_order = _minimal(
        st.sampled_from([1, 10]), lambda value: True, shrink=shrink
    )
    # The same numeric set, drawn as integers, shrinks toward zero.
    toward_zero = _minimal(
        st.integers(min_value=0, max_value=30),
        lambda value: value in (10, 20, 30),
        shrink=shrink,
    )
    # Zero is even, and it is below 17, so the filter rejects it. The least
    # remaining value is 18.
    filtered = _minimal(
        st.integers(min_value=0, max_value=200).filter(
            lambda value: value % 2 == 0 and value >= 17
        ),
        lambda value: True,
        shrink=shrink,
    )
    # Preimage n shrinks toward 0. Image 20-n is <= 2 only for n >= 18.
    # The simplest preimage is 18, so the reported image is 2, not 0.
    preimage = _minimal(
        st.integers(min_value=0, max_value=20).map(lambda value: 20 - value),
        lambda value: value <= 2,
        shrink=shrink,
    )
    direct_zero = _minimal(
        st.integers(min_value=0, max_value=2), lambda value: True, shrink=shrink
    )
    duplicate = _minimal(
        st.lists(
            st.integers(min_value=0, max_value=5), min_size=1, max_size=6
        ),
        lambda values: len(values) != len(set(values)),
        shrink=shrink,
    )
    mixed = _minimal(
        st.lists(
            st.sampled_from([0, 0.0]), unique=True, min_size=1, max_size=2
        ),
        lambda values: True,
        shrink=shrink,
    )
    mixed_report = (len(mixed), type(mixed[0]).__name__, mixed[0] == 0)
    exhausted = _clean_or_value(
        st.lists(
            st.sampled_from([1, 2, 3]).filter(lambda value: value != 1),
            unique=True,
            min_size=3,
            max_size=3,
        ),
        shrink=shrink,
    )

    expected = {
        "sampled_from_earlier_element": 10,
        "sampled_from_reversed_list": 1,
        "integers_toward_zero": 10,
        "filter_rejects_zero_target": 18,
        "map_shrinks_preimage_not_image": 2,
        "direct_integers_shrink_to_zero": 0,
        "list_shrinks_to_duplicate_pair": [0, 0],
        "unique_zero_and_signed_float": (1, "int", True),
        "unique_filtered_sample_is_unsatisfiable": "clean-unsatisfiable",
    }
    actual = {
        "sampled_from_earlier_element": index_order,
        "sampled_from_reversed_list": reversed_order,
        "integers_toward_zero": toward_zero,
        "filter_rejects_zero_target": filtered,
        "map_shrinks_preimage_not_image": preimage,
        "direct_integers_shrink_to_zero": direct_zero,
        "list_shrinks_to_duplicate_pair": duplicate,
        "unique_zero_and_signed_float": mixed_report,
        "unique_filtered_sample_is_unsatisfiable": exhausted,
    }
    failed = 0
    for name in expected:
        ok = actual[name] == expected[name]
        failed += not ok
        lines.append(
            f"{'PASS' if ok else 'FAIL'} {name}: "
            f"actual={actual[name]!r} expected={expected[name]!r}"
        )
    lines.append(f"checks={len(expected)} failed={failed}")
    return failed == 0, "\n".join(lines)


def main(argv: list[str]) -> int:
    if argv not in ([], ["--no-shrink"]):
        print("usage: shrink_regression.py [--no-shrink]", file=sys.stderr)
        return 2
    ok, report = evaluate(shrink=argv == [])
    print(report)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
