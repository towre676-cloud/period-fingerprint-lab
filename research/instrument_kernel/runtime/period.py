"""Exact factorial periods. Replay K=5 witnesses and certify a sparse refinement."""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path

_DATA = Path(__file__).resolve().parents[1] / "examples" / "period_data"
_FIXTURES = {
    "dimension_changing_25809": "cfcd50bb631ba08120bc30a129254cdc8b7d512056f8ca6c73de9b36e7d35abd",
    "same_dimension_25877": "fceb2c95b530c620d2251dad2f66d96b7ef3cbf95b9f94e5726d10234fcb93ee",
}
_MAX = 26_000
_SCHEMA = "period/1"
# Selected by the greedy binary-rank calculation at the common cap.
_PANEL = (155893, 155783, 154849, 154669, 154667, 154589, 154111,
          153757, 153523, 153421, 152953, 152393, 151433)


def _check(ok, why):
    if not ok:
        raise ValueError(why)


def _read(req):
    _check(type(req) is dict and len(req) == 1, "supply cap, fixture or signed_weights")
    if "cap" in req:
        n = req["cap"]
        _check(type(n) is int and 1 <= n <= _MAX, "cap must be in 1..26000")
        return n
    if "fixture" in req:
        name = req["fixture"]
        _check(type(name) is str and name in _FIXTURES, "unknown period fixture")
        raw = (_DATA / f"collision_{name}.json").read_bytes()
        _check(hashlib.sha256(raw).hexdigest() == _FIXTURES[name], "corrupt witness")
        data = json.loads(raw)
    else:
        data = req.get("signed_weights")
    _check(type(data) is dict and data, "expected a nonempty signed_weights object")
    u = {}
    for a, c in data.items():
        _check(type(a) is str and re.fullmatch("[1-9][0-9]{0,4}", a)
               and int(a) <= _MAX, "invalid weight")
        _check(type(c) is str and re.fullmatch("-?[1-9][0-9]{0,1023}", c),
               "multiplicities must be canonical nonzero decimal strings up to 1024 digits")
        u[int(a)] = int(c)
    _check(sum(a*c for a, c in u.items()) == 0, "different total weights")
    return u


def _sieve(n):
    flags = bytearray([1]) * (n+1)
    flags[:2] = bytes(2)
    for p in range(2, math.isqrt(n)+1):
        if flags[p]:
            flags[p*p::p] = bytes((n-p*p)//p+1)
    return [p for p in range(2, n+1) if flags[p]]


def _spf(n):
    """Independent smallest-prime-factor table for the checker."""
    table = list(range(n+1))
    for p in range(2, math.isqrt(n)+1):
        if table[p] == p:
            for j in range(p*p, n+1, p):
                if table[j] == j:
                    table[j] = p
    return table


def _legendre(tail, m, primes):
    """Sum signed factorial valuations by thresholds at multiples of p^r."""
    end = (len(tail)-1)*m
    for p in primes:
        if p > end:
            break
        v, q = 0, p
        while q <= end:
            v += sum(tail[(j+m-1)//m] for j in range(q, end+1, q))
            q *= p
        if v:
            yield p, v


def _factor(tail, m, table):
    """Factor each integer separately, accumulating repeated prime factors."""
    d = {}
    for j in range(2, (len(tail)-1)*m+1):
        c = tail[1+(j-1)//m]
        if c:
            while j > 1:
                p = table[j]
                d[p] = d.get(p, 0) + c
                j //= p
    return sorted((p, v) for p, v in d.items() if v)


def _observe(u, checking):
    n = max(u)
    tail = [0]*(n+1)
    for a in range(n, 0, -1):
        tail[a] = u.get(a, 0) + (tail[a+1] if a < n else 0)
    pos = sum(c for c in u.values() if c > 0)
    neg = pos - sum(u.values())
    H = sum(a*c for a, c in u.items() if c > 0)
    checks = []
    data = _spf(6*n) if checking else _sieve(6*n)
    for m in range(1, 7):
        row = dict((_factor if checking else _legendre)(tail, m, data))
        first = min(row) if row else None
        checks.append(dict(m=m, differing_primes=len(row),
                           first_denominator_delta=[first, str(row[first])] if row else None))
    return dict(schema=_SCHEMA, kind="pair", cap=n, support=len(u),
                gcd=str(math.gcd(*u.values())), total_weight=str(H),
                counts=[str(pos), str(neg)], same_dimension=pos == neg,
                common_unit_padding=2*n, checks=checks,
                first_difference=next((r["m"] for r in checks if r["differing_primes"]), None),
                panel_26000_nonzero=[[p, str(row[p])] for p in _PANEL if p in row])


def _candidate_rows(n, primes):
    # Short threshold rows first for sparse elimination. The weight row is last.
    for _, m, p in sorted((m*n//p, m, p) for m in range(1, 6)
                          for p in primes if p <= m*n):
        q, bits = p, 0
        while q <= m*n:
            for j in range(q, m*n+1, q):
                bits ^= 1 << ((j-1)//m)
            q *= p
        yield bits
    yield (1 << n)-1


def _direct_rows(n, table):
    """Accumulate the parity of every factor in the interval ((a-1)m,am]."""
    rows = {}
    for m in range(1, 6):
        for a in range(1, n+1):
            mask = 1 << (a-1)
            for j in range((a-1)*m+1, a*m+1):
                while j > 1:
                    p = table[j]
                    key = (m*n//p, m, p)
                    rows[key] = rows.get(key, 0) ^ mask
                    j //= p
    for key in sorted(rows):
        yield rows[key]
    yield (1 << n)-1


def _rank(n, checking):
    """Extend K=5 using only primes p > 3n, so each added row is a singleton."""
    if checking:
        table = _spf(6*n)
        rows = _direct_rows(n, table)
        candidates = (p for p in range(6*n, 3*n, -1) if table[p] == p)
    else:
        primes = _sieve(6*n)
        rows = _candidate_rows(n, primes)
        candidates = (p for p in reversed(primes) if p > 3*n)
    basis = {}

    def insert(bits):
        while bits:
            lead = bits.bit_length()
            if lead not in basis:
                basis[lead] = bits
                return True
            bits ^= basis[lead]
        return False

    for bits in rows:
        insert(bits)
    before = len(basis)
    chosen = []
    for p in candidates:
        if len(basis) == n:
            break
        if insert(1 << ((p-1)//6)):
            chosen.append(p)
    return dict(schema=_SCHEMA, kind="rank", cap=n, modulus=2, rank_k5_with_total=before,
                sixth_primes=chosen, rank_refined=len(basis), injectivity_certified=len(basis) == n)


def _compute(request, checking):
    obj = _read(request)
    return _rank(obj, checking) if type(obj) is int else _observe(obj, checking)


def build(request: dict) -> dict:
    return _compute(request, False)


def _compare(expected, actual):
    _check(type(expected) is type(actual), "wrong period certificate type")
    if type(expected) is dict:
        _check(expected.keys() == actual.keys(), "wrong period certificate keys")
        for key in expected:
            _compare(expected[key], actual[key])
    elif type(expected) is list:
        _check(len(expected) == len(actual), "wrong period certificate length")
        for left, right in zip(expected, actual):
            _compare(left, right)
    else:
        _check(expected == actual, "period certificate mismatch")


def verify(request: dict, result: dict) -> None:
    """Recompute all valuation rows by direct integer factorizations."""
    _compare(_compute(request, True), result)


def examples() -> dict:
    return {"period-k5-different": {"fixture": "dimension_changing_25809"},
            "period-k5-same": {"fixture": "same_dimension_25877"},
            "period-sparse-sixth": {"cap": _MAX}}
