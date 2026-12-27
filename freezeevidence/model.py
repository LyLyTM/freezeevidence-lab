"""Exact rational model of frozen-evidence context-dependent release.

Contexts: 0=home (sensitive, unconditional prohibition), 1=work,
2=transit, 3=public.  Each record carries a calibrated set S of
plausible contexts frozen at record time.  Generation: with
probability 1-alpha the set covers the true context c; with
probability alpha it misses (c not in S) -- the conformal error.
Every other context is included independently with probability q
(set width).  Frozen policy: release iff home not in S, i.e. every
feasible context permits access.

All probabilities are exact Fractions; the population is enumerated
over (c, S) and, where needed, point predictions / redraws.
"""
from fractions import Fraction
from itertools import combinations

HOME = 0
CONTEXTS = (0, 1, 2, 3)
NAMES = ("home", "work", "transit", "public")
PRIOR = (Fraction(2, 5), Fraction(3, 10), Fraction(1, 10), Fraction(1, 5))
ALPHA = Fraction(1, 10)   # conformal miss rate
Q = Fraction(1, 2)        # inclusion prob. for non-true contexts
ACC = Fraction(3, 4)      # point-prediction accuracy


def all_subsets():
    out = []
    for r in range(len(CONTEXTS) + 1):
        out.extend(frozenset(s) for s in combinations(CONTEXTS, r))
    return out


def set_prob(c, S, alpha=ALPHA, q=Q):
    """P(frozen set = S | true context c)."""
    p = Fraction(1)
    if c in S:
        p *= 1 - alpha
    else:
        p *= alpha
    for x in CONTEXTS:
        if x == c:
            continue
        p *= q if x in S else 1 - q
    return p


def population(alpha=ALPHA, q=Q):
    """Yield (c, S, prob) over the full enumerated population."""
    for c in CONTEXTS:
        for S in all_subsets():
            p = PRIOR[c] * set_prob(c, S, alpha, q)
            if p:
                yield c, S, p


def metrics(release, alpha=ALPHA, q=Q):
    """release(c, S) -> bool (may ignore c for honest policies).

    Returns exposure P(release & home), utility P(release & not home),
    answer rate, P(home | released), withheld-permitted mass.
    """
    exposure = utility = withheld = Fraction(0)
    for c, S, p in population(alpha, q):
        if release(c, S):
            if c == HOME:
                exposure += p
            else:
                utility += p
        elif c != HOME:
            withheld += p
    answer = exposure + utility
    return {
        "exposure": exposure,
        "utility": utility,
        "answer": answer,
        "posterior_home": exposure / answer if answer else Fraction(0),
        "withheld_permitted": withheld,
    }


def frozen(c, S):
    return HOME not in S


def oracle(c, S):
    return c != HOME


def point_metrics(acc=ACC):
    """Release iff point prediction != home.  Prediction correct with
    prob acc, else uniform over the other three contexts."""
    exposure = utility = withheld = Fraction(0)
    for c in CONTEXTS:
        for pred in CONTEXTS:
            p = PRIOR[c] * (acc if pred == c else (1 - acc) / 3)
            if pred != HOME:
                if c == HOME:
                    exposure += p
                else:
                    utility += p
            elif c != HOME:
                withheld += p
    answer = exposure + utility
    return {"exposure": exposure, "utility": utility, "answer": answer,
            "posterior_home": exposure / answer,
            "withheld_permitted": withheld}


def interval_metrics(p_current_home):
    """Request-time context for the whole interval: one inferred
    context (home with prob p_current_home, independent of the
    record) decides every record in the interval."""
    exposure = PRIOR[HOME] * (1 - p_current_home)
    utility = (1 - PRIOR[HOME]) * (1 - p_current_home)
    answer = exposure + utility
    return {"exposure": exposure, "utility": utility, "answer": answer,
            "posterior_home": exposure / answer if answer else Fraction(0),
            "withheld_permitted": (1 - PRIOR[HOME]) * p_current_home}


def home_release_prob(alpha=ALPHA, q=Q):
    """P(release | c=home) under the frozen policy: exactly alpha,
    because home is excluded from S iff the set misses."""
    return sum(set_prob(HOME, S, alpha, q)
               for S in all_subsets() if HOME not in S)


def repeated_exposure(n, mode, alpha=ALPHA, q=Q, acc=ACC):
    """P(a given at-home record is exposed at least once in n targeted
    requests).  Frozen evidence is deterministic per record, so the
    probability never grows; re-inference / point prediction re-rolls
    the dice on every request."""
    if mode == "frozen":
        return home_release_prob(alpha, q)
    if mode == "redraw":
        r = home_release_prob(alpha, q)
    elif mode == "point":
        r = 1 - acc
    else:
        raise ValueError(mode)
    return 1 - (1 - r) ** n


def subset_census(alpha=ALPHA, q=Q):
    """For every frozen set S: P(S), P(home|S), frozen decision."""
    rows = []
    for S in all_subsets():
        mass = {c: PRIOR[c] * set_prob(c, S, alpha, q) for c in CONTEXTS}
        total = sum(mass.values())
        rows.append({
            "S": S, "prob": total,
            "posterior_home": mass[HOME] / total if total else Fraction(0),
            "release": HOME not in S,
            "exposure_mass": mass[HOME] if HOME not in S else Fraction(0),
            "utility_mass": (total - mass[HOME]) if HOME not in S else Fraction(0),
        })
    return rows


def optimal_release_sets(lam, alpha=ALPHA, q=Q):
    """Choose which subset types to release minimising
    exposure + lam * withheld-permitted.  The cost is separable per
    subset type, so the exact optimum is a posterior threshold rule:
    release type S iff home_mass(S) < lam * permitted_mass(S).
    (Verified against brute force over all 2^16 choices in tests.)"""
    exposure = withheld = Fraction(0)
    chosen = []
    for row in subset_census(alpha, q):
        home_mass = row["prob"] * row["posterior_home"]
        perm_mass = row["prob"] - home_mass
        if home_mass < lam * perm_mass:
            exposure += home_mass
            chosen.append(row["S"])
        else:
            withheld += perm_mass
    return exposure + lam * withheld, frozenset(chosen), exposure, withheld


def optimal_bruteforce(lam, alpha=ALPHA, q=Q):
    """Brute-force check over all 2^16 release choices of types."""
    rows = subset_census(alpha, q)
    masses = [(r["prob"] * r["posterior_home"],
               r["prob"] * (1 - r["posterior_home"])) for r in rows]
    best = None
    for mask in range(1 << len(rows)):
        exposure = withheld = Fraction(0)
        for i, (h, p) in enumerate(masses):
            if mask >> i & 1:
                exposure += h
            else:
                withheld += p
        cost = exposure + lam * withheld
        if best is None or cost < best:
            best = cost
    return best


def frozen_cost(lam, alpha=ALPHA, q=Q):
    m = metrics(frozen, alpha, q)
    return m["exposure"] + lam * m["withheld_permitted"]


def recalibration(alpha_old, q_old, alpha_new, q_new):
    """Independent redraw of the frozen set with new calibration.
    Returns old/new exposure and utility, newly exposed mass (home
    records safe under the old set, exposed under the new one --
    outside the original error set), and rescued mass."""
    old = metrics(frozen, alpha_old, q_old)
    new = metrics(frozen, alpha_new, q_new)
    newly = rescued = Fraction(0)
    for S_old in all_subsets():
        for S_new in all_subsets():
            p = (PRIOR[HOME] * set_prob(HOME, S_old, alpha_old, q_old)
                 * set_prob(HOME, S_new, alpha_new, q_new))
            if HOME in S_old and HOME not in S_new:
                newly += p
            if HOME not in S_old and HOME in S_new:
                rescued += p
    return {"old": old, "new": new, "newly_exposed": newly,
            "rescued": rescued}


def correlated_misses(t, alpha=ALPHA):
    """t at-home records.  Independent misses vs one shared calibration
    failure (all miss together with prob alpha).  Same expected count,
    very different tail."""
    ind_any = 1 - (1 - alpha) ** t
    ind_all = alpha ** t
    ind_var = t * alpha * (1 - alpha)
    shared_var = t * t * alpha * (1 - alpha)
    return {"expected": t * alpha,
            "ind_any": ind_any, "ind_all": ind_all, "ind_var": ind_var,
            "shared_any": alpha, "shared_all": alpha,
            "shared_var": shared_var}


def aci_stream(steps, gamma, target, shift_at=None, shift=Fraction(0),
               alpha0=None):
    """Adaptive conformal inference on a miss stream, exact DP over
    the alpha state.  Update: alpha <- clip(alpha + gamma*(target -
    miss), 0, 1).  Miss probability at state a is a before the shift
    and min(1, a+shift) after it (distribution shift makes the
    calibrated set under-cover).  Returns expected misses, expected
    misses after shift, and the final alpha distribution."""
    if alpha0 is None:
        alpha0 = target
    dist = {alpha0: Fraction(1)}
    exp_miss = exp_miss_after = Fraction(0)
    for t in range(steps):
        nxt = {}
        for a, pa in dist.items():
            miss_p = a
            if shift_at is not None and t >= shift_at:
                miss_p = min(Fraction(1), a + shift)
            exp_miss += pa * miss_p
            if shift_at is not None and t >= shift_at:
                exp_miss_after += pa * miss_p
            for miss, pm in ((1, miss_p), (0, 1 - miss_p)):
                if not pm:
                    continue
                a2 = a + gamma * (target - miss)
                a2 = max(Fraction(0), min(Fraction(1), a2))
                nxt[a2] = nxt.get(a2, Fraction(0)) + pa * pm
        dist = nxt
    return {"expected_misses": exp_miss,
            "expected_misses_after_shift": exp_miss_after,
            "final_dist": dist,
            "expected_alpha": sum(a * p for a, p in dist.items())}


def feedback_limit(batch, budget_per_round, rounds):
    """A batch of permitted records; enforcing the feedback limit
    (misses awaiting correct feedback) caps releases at
    budget_per_round per round.  Returns share returned by round 1
    and by the end, with and without the limit."""
    capped_first = min(batch, budget_per_round)
    capped_end = min(batch, budget_per_round * rounds)
    return {"first_share": Fraction(capped_first, batch),
            "end_share": Fraction(capped_end, batch),
            "unlimited_first_share": Fraction(1)}


def targeted_counts(per=1000, alpha=ALPHA, q=Q, acc=ACC):
    """Attacker targets records known (reference labels) to be at
    home: expected exposed per `per` targeted at-home records."""
    return {
        "frozen": per * home_release_prob(alpha, q),
        "point": per * (1 - acc),
        "redraw_10_requests": per * repeated_exposure(10, "redraw", alpha, q),
        "interval_p_home_1_5": per * Fraction(4, 5),
    }
