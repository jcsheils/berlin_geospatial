"""Penalised-likelihood mixed models with group-level random effects, using numpy and scipy only.

The model for row i in group g(i) is

    eta_i = offset_i + X_i beta + sum_j Z_ij gamma_{g(i), j},    gamma_{g, j} ~ N(0, tau_{c(j)})

with a negative-binomial (log link), Bernoulli (logit) or Gaussian (identity) outcome. The
random effects are estimated at their conditional modes, jointly with the fixed effects, by
Fisher scoring on the penalised likelihood with step-halving (the joint information matrix is
small: fixed effects plus groups x k), and the variances by Laplace-EM:
tau_c is the mean over its effects of gamma^2 plus the conditional variance from that
group's block of the information matrix (as in penalised quasi-likelihood). Uncertainty for
the fixed effects is a cluster sandwich over the joint penalised fit, so clusters of days
can carry the correlation that citywide weather induces.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math

import numpy as np
from scipy import linalg, optimize, sparse, special

FAMILIES = ("negbin", "bernoulli", "gaussian")


@dataclass
class Design:
    y: np.ndarray
    X: np.ndarray
    group: np.ndarray
    Z: np.ndarray
    components: np.ndarray  # variance component of each Z column
    offset: np.ndarray | None = None
    names: list[str] = field(default_factory=list)
    n_groups: int | None = None  # groups absent from these rows keep a zero effect

    def __post_init__(self):
        self.y = np.asarray(self.y, float)
        self.X = np.asarray(self.X, float)
        self.Z = np.asarray(self.Z, float)
        self.group = np.asarray(self.group, int)
        self.components = np.asarray(self.components, int)
        self.offset = np.zeros(len(self.y)) if self.offset is None else np.asarray(self.offset, float)
        self.groups = int(self.group.max()) + 1 if self.n_groups is None else int(self.n_groups)


@dataclass
class Fit:
    family: str
    beta: np.ndarray
    gamma: np.ndarray  # groups x k
    tau: np.ndarray  # one variance per component
    scale: float  # NB theta, Gaussian sigma; nan for Bernoulli
    eta: np.ndarray
    iterations: int
    converged: bool
    names: list[str]
    cov_beta: np.ndarray | None = None

    def mean(self, eta: np.ndarray | None = None) -> np.ndarray:
        eta = self.eta if eta is None else eta
        if self.family == "negbin":
            return np.exp(eta)
        if self.family == "bernoulli":
            return special.expit(eta)
        return eta


def linear_predictor(d: Design, beta: np.ndarray, gamma: np.ndarray) -> np.ndarray:
    return d.offset + d.X @ beta + np.einsum("ij,ij->i", d.Z, gamma[d.group])


def _loglik_parts(family: str, y: np.ndarray, eta: np.ndarray, log_scale: float):
    """Log-likelihood, its derivative in eta, the Fisher weight and the derivative in log scale."""
    if family == "negbin":
        theta = math.exp(log_scale)
        mu = np.exp(eta)
        log_ratio = np.log(theta) - np.logaddexp(math.log(theta), eta)  # log(theta / (theta + mu))
        ll = (special.gammaln(y + theta) - special.gammaln(theta) - special.gammaln(y + 1)
              + theta * log_ratio + y * (eta - np.logaddexp(math.log(theta), eta)))
        score = (y - mu) * np.exp(log_ratio)
        weight = mu * np.exp(log_ratio)
        d_scale = theta * (special.digamma(y + theta) - special.digamma(theta) + log_ratio + 1 - (y + theta) / (theta + mu))
        return ll.sum(), score, weight, d_scale.sum()
    if family == "bernoulli":
        p = special.expit(eta)
        ll = y * eta - np.logaddexp(0.0, eta)
        return ll.sum(), y - p, p * (1 - p), 0.0
    sigma2 = math.exp(2 * log_scale)
    r = y - eta
    ll = -0.5 * math.log(2 * math.pi * sigma2) - r ** 2 / (2 * sigma2)
    return ll.sum(), r / sigma2, np.full_like(r, 1 / sigma2), float((-1 + r ** 2 / sigma2).sum())


def _unpack(params: np.ndarray, p: int, groups: int, k: int):
    return params[:p], params[p:p + groups * k].reshape(groups, k), params[-1]


def _random_matrix(d: Design) -> sparse.csr_matrix:
    """Random-effects design as an n x (groups * k) sparse matrix, cached on the design."""
    if getattr(d, "_zs", None) is None:
        n, k = d.Z.shape
        rows = np.repeat(np.arange(n), k)
        cols = (d.group[:, None] * k + np.arange(k)).ravel()
        d._zs = sparse.csr_matrix((d.Z.ravel(), (rows, cols)), shape=(n, d.groups * k))
    return d._zs


def _penalised(d: Design, family: str, tau: np.ndarray, beta, gamma, log_scale):
    """Penalised negative log-likelihood, its gradient in (beta, gamma), and the Fisher weight."""
    eta = linear_predictor(d, beta, gamma)
    ll, score, weight, _ = _loglik_parts(family, d.y, eta, log_scale)
    precision = 1 / tau[d.components]
    value = -ll + 0.5 * float((gamma ** 2 * precision).sum())
    grad_gamma = -np.asarray(_random_matrix(d).T @ score).reshape(d.groups, -1) + gamma * precision
    return value, np.concatenate([-(d.X.T @ score), grad_gamma.ravel()]), weight, eta


def _blocks(d: Design, weight: np.ndarray, tau: np.ndarray) -> np.ndarray:
    """Per-group information blocks for the random effects, penalty included."""
    k = d.Z.shape[1]
    out = np.zeros((d.groups, k, k))
    for a in range(k):
        for b in range(a, k):
            values = np.bincount(d.group, weight * d.Z[:, a] * d.Z[:, b], d.groups)
            out[:, a, b] = values
            out[:, b, a] = values
    out[:, np.arange(k), np.arange(k)] += 1 / tau[d.components]
    return out


def _hessian(d: Design, weight: np.ndarray, tau: np.ndarray) -> np.ndarray:
    """Joint penalised information matrix of (beta, gamma), dense; the gamma part is block-diagonal."""
    p, k, groups = d.X.shape[1], d.Z.shape[1], d.groups
    q = groups * k
    H = np.zeros((p + q, p + q))
    WX = d.X * weight[:, None]
    H[:p, :p] = d.X.T @ WX
    cross = np.asarray(_random_matrix(d).T @ WX)
    H[p:, :p] = cross
    H[:p, p:] = cross.T
    index = p + np.arange(q).reshape(groups, k)
    H[index[:, :, None], index[:, None, :]] = _blocks(d, weight, tau)
    return H


def _update_scale(d: Design, family: str, eta: np.ndarray, log_scale: float) -> float:
    if family == "bernoulli":
        return 0.0
    if family == "gaussian":
        return 0.5 * math.log(max(float(np.mean((d.y - eta) ** 2)), 1e-300))
    result = optimize.minimize_scalar(lambda s: -_loglik_parts(family, d.y, eta, s)[0], bounds=(-8.0, 12.0),
                                      method="bounded", options={"xatol": 1e-7})
    return float(result.x)


def _mode(d: Design, family: str, tau: np.ndarray, params: np.ndarray, max_iter: int = 200, tol: float = 1e-8):
    """Joint mode of (beta, gamma) given tau, alternating with the NB or Gaussian scale."""
    p, k = d.X.shape[1], d.Z.shape[1]
    params = params.copy()
    for iteration in range(1, max_iter + 1):
        beta, gamma, log_scale = _unpack(params, p, d.groups, k)
        value, grad, weight, eta = _penalised(d, family, tau, beta, gamma, log_scale)
        step = linalg.solve(_hessian(d, weight, tau), -grad, assume_a="pos")
        slope = float(grad @ step)
        t = 1.0
        while True:
            trial = params.copy()
            trial[:-1] += t * step
            b, g, _ = _unpack(trial, p, d.groups, k)
            new_value, _, _, new_eta = _penalised(d, family, tau, b, g, log_scale)
            if new_value <= value + 1e-4 * t * slope or t < 1e-10:
                break
            t /= 2
        new_scale = _update_scale(d, family, new_eta, log_scale)
        trial[-1] = new_scale
        params = trial
        if -slope < tol and abs(new_scale - log_scale) < 1e-6:
            return params, True, iteration
    return params, False, max_iter


def fit(d: Design, family: str, tau: np.ndarray | None = None, update_tau: bool = True,
        max_outer: int = 200, tol: float = 1e-3, start: np.ndarray | None = None) -> Fit:
    if family not in FAMILIES:
        raise ValueError(family)
    p, k = d.X.shape[1], d.Z.shape[1]
    n_components = int(d.components.max()) + 1
    tau = np.full(n_components, 0.5) if tau is None else np.asarray(tau, float).copy()
    if start is None:
        start = np.zeros(p + d.groups * k + 1)
        start[-1] = math.log(1.0) if family == "negbin" else (math.log(np.std(d.y) + 1e-6) if family == "gaussian" else 0.0)
    params = start.copy()
    converged = False
    for outer in range(1, max_outer + 1):
        params, inner_ok, _ = _mode(d, family, tau, params)
        if not update_tau:
            converged = inner_ok
            break
        beta, gamma, log_scale = _unpack(params, p, d.groups, k)
        eta = linear_predictor(d, beta, gamma)
        weight = _loglik_parts(family, d.y, eta, log_scale)[2]
        conditional = np.linalg.inv(_blocks(d, weight, tau))
        second_moment = gamma ** 2 + conditional[:, np.arange(k), np.arange(k)]
        new_tau = np.array([second_moment[:, d.components == c].mean() if (d.components == c).any() else tau[c]
                            for c in range(n_components)])
        new_tau = np.maximum(new_tau, 1e-8)
        change = float(np.max(np.abs(np.log(new_tau) - np.log(tau))))
        tau = new_tau
        if change < tol:
            params, inner_ok, _ = _mode(d, family, tau, params)
            converged = inner_ok
            break
    beta, gamma, log_scale = _unpack(params, p, d.groups, k)
    eta = linear_predictor(d, beta, gamma)
    scale = math.exp(log_scale) if family != "bernoulli" else float("nan")
    out = Fit(family, beta, gamma, tau, scale, eta, outer, converged, list(d.names))
    out.start = params
    return out


def sandwich(d: Design, f: Fit, cluster: np.ndarray) -> np.ndarray:
    """Cluster sandwich covariance of beta from the joint penalised fit (random effects as parameters)."""
    p, k, groups = d.X.shape[1], d.Z.shape[1], d.groups
    log_scale = math.log(f.scale) if f.family != "bernoulli" else 0.0
    _, score, weight, _ = _loglik_parts(f.family, d.y, f.eta, log_scale)
    q = groups * k
    H = _hessian(d, weight, f.tau)
    ids, cluster_index = np.unique(cluster, return_inverse=True)
    C = len(ids)
    S = np.zeros((C, p + q))
    for a in range(p):
        S[:, a] = np.bincount(cluster_index, score * d.X[:, a], C)
    flat = cluster_index * q + d.group * k
    for j in range(k):
        S[:, p:] += np.bincount(flat + j, score * d.Z[:, j], C * q).reshape(C, q)
    meat = C / (C - 1) * S.T @ S
    bread = linalg.inv(H)
    return (bread @ meat @ bread)[:p, :p]


def natural_spline(x: np.ndarray, knots: np.ndarray, center: float | None = None) -> np.ndarray:
    """Natural cubic spline basis (linear term plus K-2 columns), linear beyond the boundary knots.

    Truncated-power form of Hastie, Tibshirani and Friedman (2009, eq. 5.4-5.5); columns are
    shifted so the basis is zero at `center` when given.
    """
    x = np.asarray(x, float)
    knots = np.sort(np.asarray(knots, float))
    last = knots[-1]

    def d(kn):
        return (np.maximum(x - kn, 0) ** 3 - np.maximum(x - last, 0) ** 3) / (last - kn)

    columns = [x] + [d(knots[j]) - d(knots[-2]) for j in range(len(knots) - 2)]
    basis = np.column_stack(columns)
    if center is not None:
        basis = basis - natural_spline(np.array([center]), knots)[0]
    return basis
