import unittest
from fractions import Fraction as F

from freezeevidence import model as M


class TestFrozenEvidence(unittest.TestCase):
    def test_population_normalised(self):
        self.assertEqual(sum(p for _, _, p in M.population()), 1)
        for c in M.CONTEXTS:
            self.assertEqual(
                sum(M.set_prob(c, S) for S in M.all_subsets()), 1)

    def test_cover_probability_is_one_minus_alpha(self):
        for c in M.CONTEXTS:
            cover = sum(M.set_prob(c, S) for S in M.all_subsets() if c in S)
            self.assertEqual(cover, 1 - M.ALPHA)

    def test_home_release_prob_equals_alpha_exactly(self):
        for alpha in [F(0), F(1, 20), F(1, 10), F(2, 5)]:
            for q in [F(0), F(1, 4), F(1, 2), F(1)]:
                self.assertEqual(M.home_release_prob(alpha, q), alpha)

    def test_exposure_bound_tight_and_utility_alpha_free(self):
        for alpha in [F(0), F(1, 20), F(1, 5)]:
            m = M.metrics(M.frozen, alpha=alpha)
            self.assertEqual(m["exposure"], alpha * M.PRIOR[0])
            self.assertEqual(m["utility"], F(3, 10))

    def test_width_costs_utility_not_safety(self):
        utils = [M.metrics(M.frozen, q=q)["utility"]
                 for q in [F(0), F(1, 4), F(1, 2), F(3, 4), F(1)]]
        self.assertEqual(utils, [F(3, 5), F(9, 20), F(3, 10), F(3, 20), F(0)])
        for q in [F(0), F(1, 2), F(1)]:
            self.assertEqual(M.metrics(M.frozen, q=q)["exposure"], F(1, 25))

    def test_policy_table(self):
        self.assertEqual(M.metrics(M.frozen)["exposure"], F(1, 25))
        self.assertEqual(M.point_metrics()["exposure"], F(1, 10))
        self.assertEqual(M.interval_metrics(F(1, 5))["exposure"], F(8, 25))
        self.assertEqual(M.metrics(M.oracle)["utility"], F(3, 5))

    def test_repeated_requests_frozen_never_grows(self):
        for n in [1, 2, 10, 50]:
            self.assertEqual(M.repeated_exposure(n, "frozen"), F(1, 10))
        self.assertEqual(M.repeated_exposure(10, "redraw"),
                         1 - F(9, 10) ** 10)
        self.assertGreater(M.repeated_exposure(10, "point"),
                           M.repeated_exposure(10, "redraw"))

    def test_census_empty_set_posterior_is_prior(self):
        rows = {r["S"]: r for r in M.subset_census()}
        self.assertEqual(rows[frozenset()]["posterior_home"], M.PRIOR[0])
        self.assertTrue(rows[frozenset()]["release"])
        self.assertEqual(rows[frozenset(M.CONTEXTS)]["posterior_home"],
                         M.PRIOR[0])
        self.assertFalse(rows[frozenset(M.CONTEXTS)]["release"])
        self.assertEqual(sum(r["prob"] for r in rows.values()), 1)

    def test_optimal_matches_bruteforce(self):
        for lam in [F(1, 5), F(1)]:
            self.assertEqual(M.optimal_release_sets(lam)[0],
                             M.optimal_bruteforce(lam))

    def test_frozen_never_cost_optimal(self):
        # Frozen releases the empty set (posterior 2/5) yet withholds
        # types with lower posterior, so no lambda makes it optimal.
        for lam in [F(1, 100), F(1, 20), F(1, 5), F(1, 2), F(1), F(2), F(10)]:
            self.assertLess(M.optimal_release_sets(lam)[0],
                            M.frozen_cost(lam))

    def test_recalibration_new_victims(self):
        r = M.recalibration(F(1, 10), F(1, 2), F(1, 20), F(1, 2))
        self.assertEqual(r["new"]["exposure"], F(1, 50))
        self.assertEqual(r["newly_exposed"], F(9, 500))
        self.assertEqual(r["rescued"], F(19, 500))
        # identity: new = old - rescued + newly exposed
        self.assertEqual(r["new"]["exposure"],
                         r["old"]["exposure"] - r["rescued"]
                         + r["newly_exposed"])

    def test_recalibration_width_only_churns(self):
        r = M.recalibration(F(1, 10), F(1, 2), F(1, 10), F(1, 4))
        self.assertEqual(r["new"]["exposure"], r["old"]["exposure"])
        self.assertEqual(r["newly_exposed"], r["rescued"])
        self.assertGreater(r["newly_exposed"], F(0))

    def test_correlated_misses_same_mean_worse_tail(self):
        r = M.correlated_misses(34)
        self.assertEqual(r["expected"], F(17, 5))
        self.assertEqual(r["shared_all"], F(1, 10))
        self.assertLess(r["ind_all"], F(1, 10) ** 30)
        self.assertEqual(r["shared_var"], 34 * r["ind_var"])

    def test_aci_no_shift_near_target_and_shift_hurts(self):
        base = M.aci_stream(100, F(1, 100), F(1, 10))
        self.assertLess(abs(float(base["expected_misses"] - 10)), 1e-6)
        shifted = M.aci_stream(100, F(1, 20), F(1, 10),
                               shift_at=50, shift=F(3, 10))
        naive_after = 50 * (F(1, 10) + F(3, 10))
        self.assertLess(shifted["expected_misses_after_shift"], naive_after)
        self.assertGreater(shifted["expected_misses_after_shift"], 5)
        self.assertEqual(sum(shifted["final_dist"].values()), 1)

    def test_aci_large_gamma_worse_without_shift(self):
        small = M.aci_stream(100, F(1, 100), F(1, 10))["expected_misses"]
        large = M.aci_stream(100, F(1, 5), F(1, 10))["expected_misses"]
        self.assertGreater(large, small)

    def test_feedback_limit(self):
        r = M.feedback_limit(100, 48, 2)
        self.assertEqual(r["first_share"], F(12, 25))
        self.assertEqual(r["end_share"], F(24, 25))

    def test_targeted_counts(self):
        t = M.targeted_counts()
        self.assertEqual(t["frozen"], 100)
        self.assertEqual(t["point"], 250)
        self.assertEqual(t["interval_p_home_1_5"], 800)


if __name__ == "__main__":
    unittest.main()
