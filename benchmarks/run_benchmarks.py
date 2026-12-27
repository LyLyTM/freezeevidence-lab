"""Print the ten exact tables of freezeevidence-lab."""
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from freezeevidence import model as M

F = Fraction


def fmt(x):
    if x.denominator > 10**7:
        return f"~{float(x):.4f}"
    return f"{x} ({float(x):.4f})"


print("== 1. Single-request policies (alpha=1/10, q=1/2, acc=3/4) ==")
for name, m in [("frozen", M.metrics(M.frozen)),
                ("point", M.point_metrics()),
                ("interval p_home=1/5", M.interval_metrics(F(1, 5))),
                ("oracle", M.metrics(M.oracle)),
                ("release-all", M.metrics(lambda c, S: True))]:
    print(f"{name:22s} exposure={fmt(m['exposure'])} utility={fmt(m['utility'])} "
          f"answer={fmt(m['answer'])} P(home|rel)={fmt(m['posterior_home'])} "
          f"withheld={fmt(m['withheld_permitted'])}")

print("\n== 2. Alpha sweep (q=1/2): exposure bound = alpha * P(home) ==")
for alpha in [F(0), F(1, 20), F(1, 10), F(1, 5), F(2, 5)]:
    m = M.metrics(M.frozen, alpha=alpha)
    print(f"alpha={alpha} exposure={fmt(m['exposure'])} bound={fmt(alpha * M.PRIOR[0])} "
          f"utility={fmt(m['utility'])} P(home|rel)={fmt(m['posterior_home'])}")

print("\n== 3. Set-width q sweep (alpha=1/10): width buys utility, not safety ==")
for q in [F(0), F(1, 4), F(1, 2), F(3, 4), F(1)]:
    m = M.metrics(M.frozen, q=q)
    print(f"q={q} exposure={fmt(m['exposure'])} utility={fmt(m['utility'])} "
          f"withheld={fmt(m['withheld_permitted'])} P(home|rel)={fmt(m['posterior_home'])}")

print("\n== 4. Repeated targeted requests on one at-home record ==")
for n in [1, 2, 5, 10, 20, 50]:
    print(f"n={n:2d} frozen={fmt(M.repeated_exposure(n, 'frozen'))} "
          f"redraw={fmt(M.repeated_exposure(n, 'redraw'))} "
          f"point={fmt(M.repeated_exposure(n, 'point'))}")
print("targeted per 1000 at-home records:", M.targeted_counts())

print("\n== 5. Census of frozen subset types (16 types) ==")
for row in sorted(M.subset_census(), key=lambda r: -r["posterior_home"]):
    names = ",".join(M.NAMES[i] for i in sorted(row["S"])) or "(empty)"
    print(f"S={{{names:28s}}} P(S)={fmt(row['prob'])} "
          f"P(home|S)={fmt(row['posterior_home'])} release={row['release']}")

print("\n== 6. Frozen rule vs cost-optimal release sets ==")
for lam in [F(1, 20), F(1, 5), F(1), F(4)]:
    cost, chosen, exp_, withheld = M.optimal_release_sets(lam)
    fc = M.frozen_cost(lam)
    print(f"lambda={lam} optimal cost={fmt(cost)} frozen cost={fmt(fc)} "
          f"opt exposure={fmt(exp_)} opt withheld={fmt(withheld)} "
          f"types released={len(chosen)}/16")

print("\n== 7. Recalibration: exposure moves, new victims appear ==")
for a2, q2 in [(F(1, 20), F(1, 2)), (F(1, 10), F(1, 4)),
               (F(1, 20), F(1, 4)), (F(1, 5), F(1, 4))]:
    r = M.recalibration(F(1, 10), F(1, 2), a2, q2)
    print(f"alpha {F(1,10)}->{a2} q {F(1,2)}->{q2}: "
          f"exposure {fmt(r['old']['exposure'])}->{fmt(r['new']['exposure'])} "
          f"utility {fmt(r['old']['utility'])}->{fmt(r['new']['utility'])} "
          f"newly_exposed={fmt(r['newly_exposed'])} rescued={fmt(r['rescued'])}")

print("\n== 8. Correlated calibration failure (t at-home records) ==")
for t in [5, 10, 34, 100]:
    r = M.correlated_misses(t)
    print(f"t={t:3d} E[count]={fmt(r['expected'])} ind P(any)={fmt(r['ind_any'])} "
          f"shared P(any)={fmt(r['shared_any'])} ind P(all)={float(r['ind_all']):.2e} "
          f"shared P(all)={fmt(r['shared_all'])} var ind={fmt(r['ind_var'])} "
          f"shared={fmt(r['shared_var'])}")

print("\n== 9. Adaptive conformal under distribution shift (exact DP) ==")
for gamma in [F(1, 100), F(1, 20), F(1, 5)]:
    base = M.aci_stream(100, gamma, F(1, 10))
    shifted = M.aci_stream(100, gamma, F(1, 10), shift_at=50, shift=F(3, 10))
    print(f"gamma={gamma} no-shift E[misses]={fmt(base['expected_misses'])} "
          f"shift@50 E[misses]={fmt(shifted['expected_misses'])} "
          f"after-shift={fmt(shifted['expected_misses_after_shift'])} "
          f"E[alpha_end]={fmt(shifted['expected_alpha'])}")

print("\n== 10. Feedback limit: permitted records returned late ==")
for batch, budget, rounds in [(100, 55, 2), (100, 50, 2), (100, 48, 2),
                              (100, 30, 4), (100, 90, 1)]:
    r = M.feedback_limit(batch, budget, rounds)
    print(f"batch={batch} budget/round={budget} rounds={rounds} "
          f"first={fmt(r['first_share'])} end={fmt(r['end_share'])} "
          f"drop_first={fmt(r['unlimited_first_share'] - r['first_share'])}")
