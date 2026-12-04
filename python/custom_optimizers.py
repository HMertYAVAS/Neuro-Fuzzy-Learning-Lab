"""eklenen metasezgisel optimizatorler: RSA ve GWO.
Orijinal optimizers.py dosyasini degistirmeden _initialize ve _result kullanir.
"""
import numpy as np
from optimizers import _initialize, _result


def optimizer_rsa(objective, lower, upper, initial, opts):
    """Reptile Search Algorithm (Abualigah et al., 2022)."""
    rng, pop, costs, best, xbest, history = _initialize(objective, lower, upper, initial, opts)
    N, D = pop.shape
    budget = opts['max_evals']
    lo, hi = np.asarray(lower, dtype=float), np.asarray(upper, dtype=float)
    span = hi - lo
    alpha, beta, eps = 0.1, 0.005, 1e-12

    max_iter = max(1, int(np.ceil((budget - len(history)) / N)))
    t = 0

    while len(history) < budget:
        t += 1
        ES = 2.0 * rng.integers(-1, 2) * (1.0 - t / max_iter)
        mean_pop = pop.mean(axis=0)

        for i in range(N):
            if len(history) >= budget:
                break
            r1 = rng.integers(N)
            r2 = rng.integers(N)

            P = alpha + (pop[i] - mean_pop) / (xbest * span + eps)
            eta = xbest * P
            R = (xbest - pop[r2]) / (xbest + eps)

            if t <= max_iter / 4:
                proposal = xbest * (-eta) * beta - R * rng.random(D)
            elif t <= 2 * max_iter / 4:
                proposal = xbest * pop[r1] * ES * rng.random(D)
            elif t <= 3 * max_iter / 4:
                proposal = xbest * P * rng.random(D)
            else:
                proposal = xbest - eta * eps - R * rng.random(D)

            proposal = np.clip(proposal, lo, hi)
            value = float(objective(proposal.copy()))
            if not np.isfinite(value):
                raise ValueError('Nonfinite RSA objective')

            if value < costs[i]:
                pop[i] = proposal
                costs[i] = value
                if value < best:
                    best = value
                    xbest = proposal.copy()
            history.append(best)

    return _result(best, xbest, history)


def optimizer_gwo(objective, lower, upper, initial, opts):
    """Grey Wolf Optimizer (Mirjalili et al., 2014)."""
    rng, pop, costs, best, xbest, history = _initialize(objective, lower, upper, initial, opts)
    N, D = pop.shape
    budget = opts['max_evals']
    lo, hi = np.asarray(lower, dtype=float), np.asarray(upper, dtype=float)

    # En iyi 3 kurt: alpha, beta, delta
    order = np.argsort(costs)
    alpha_pos, alpha_score = pop[order[0]].copy(), float(costs[order[0]])
    beta_pos, beta_score = pop[order[1]].copy(), float(costs[order[1]])
    idx_d = order[2] if N >= 3 else order[1]
    delta_pos, delta_score = pop[idx_d].copy(), float(costs[idx_d])

    max_iter = max(1, int(np.ceil((budget - len(history)) / N)))
    t = 0

    while len(history) < budget:
        t += 1
        a = 2.0 * (1.0 - t / max_iter)

        for i in range(N):
            if len(history) >= budget:
                break

            r1, r2 = rng.random(D), rng.random(D)
            A1, C1 = 2.0 * a * r1 - a, 2.0 * r2
            X1 = alpha_pos - A1 * np.abs(C1 * alpha_pos - pop[i])

            r1, r2 = rng.random(D), rng.random(D)
            A2, C2 = 2.0 * a * r1 - a, 2.0 * r2
            X2 = beta_pos - A2 * np.abs(C2 * beta_pos - pop[i])

            r1, r2 = rng.random(D), rng.random(D)
            A3, C3 = 2.0 * a * r1 - a, 2.0 * r2
            X3 = delta_pos - A3 * np.abs(C3 * delta_pos - pop[i])

            proposal = np.clip((X1 + X2 + X3) / 3.0, lo, hi)
            value = float(objective(proposal.copy()))
            if not np.isfinite(value):
                raise ValueError('Nonfinite GWO objective')

            pop[i] = proposal
            costs[i] = value

            if value < alpha_score:
                delta_score, delta_pos = beta_score, beta_pos.copy()
                beta_score, beta_pos = alpha_score, alpha_pos.copy()
                alpha_score, alpha_pos = value, proposal.copy()
            elif value < beta_score:
                delta_score, delta_pos = beta_score, beta_pos.copy()
                beta_score, beta_pos = value, proposal.copy()
            elif value < delta_score:
                delta_score, delta_pos = value, proposal.copy()

            history.append(alpha_score)

    return _result(alpha_score, alpha_pos, history)
