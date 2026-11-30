import unittest

import numpy as np

from analysis import glmm


def simulate(family: str, seed: int = 1, groups: int = 80, per_group: int = 300):
    rng = np.random.default_rng(seed)
    n = groups * per_group
    group = np.repeat(np.arange(groups), per_group)
    x = rng.normal(size=n)
    X = np.column_stack([np.ones(n), x])
    Z = np.column_stack([np.ones(n), x])
    tau = np.array([0.4, 0.05])
    gamma = rng.normal(size=(groups, 2)) * np.sqrt(tau)
    beta = np.array([-0.5, 0.3])
    eta = X @ beta + np.einsum("ij,ij->i", Z, gamma[group])
    if family == "negbin":
        theta = 2.0
        y = rng.poisson(rng.gamma(theta, np.exp(eta) / theta))
    elif family == "bernoulli":
        y = rng.random(n) < 1 / (1 + np.exp(-eta))
    else:
        y = eta + rng.normal(scale=0.7, size=n)
    design = glmm.Design(y=y, X=X, group=group, Z=Z, components=np.array([0, 1]), names=["intercept", "x"])
    cluster = np.arange(n) % 50
    return design, beta, tau, cluster


class GlmmTest(unittest.TestCase):
    def check(self, family: str, beta_tol: float, tau_ratio: float):
        design, beta, tau, cluster = simulate(family)
        f = glmm.fit(design, family)
        self.assertTrue(f.converged)
        np.testing.assert_allclose(f.beta, beta, atol=beta_tol)
        self.assertTrue(np.all(f.tau / tau < tau_ratio) and np.all(f.tau / tau > 1 / tau_ratio), f.tau)
        cov = glmm.sandwich(design, f, cluster)
        self.assertTrue(np.all(np.linalg.eigvalsh(cov) > 0))
        return f

    def test_negative_binomial_recovers_effects(self):
        f = self.check("negbin", 0.15, 2.0)
        self.assertAlmostEqual(f.scale, 2.0, delta=0.4)

    def test_bernoulli_recovers_effects(self):
        self.check("bernoulli", 0.2, 2.5)

    def test_gaussian_recovers_effects(self):
        f = self.check("gaussian", 0.15, 1.6)
        self.assertAlmostEqual(f.scale, 0.7, delta=0.03)

    def test_natural_spline_is_linear_beyond_boundary_and_centred(self):
        knots = np.array([3.0, 4.0, 5.0, 6.0, 7.0])
        x = np.array([7.0, 8.0, 9.0, 10.0])
        basis = glmm.natural_spline(x, knots)
        np.testing.assert_allclose(np.diff(basis, 2, axis=0), 0, atol=1e-9)
        centred = glmm.natural_spline(np.array([5.0]), knots, center=5.0)
        np.testing.assert_allclose(centred, 0, atol=1e-12)


if __name__ == "__main__":
    unittest.main()
