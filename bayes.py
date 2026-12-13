"""Bayesian log-linear goal model with a Gaussian Laplace posterior."""
import os
for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[key] = "1"
import numpy as np
from math import log
from dataclasses import dataclass

# Gauss-Hermite rule for a pair of correlated normal log-rates.
x, w = np.polynomial.hermite.hermgauss(9)
NODES = np.array(np.meshgrid(x, x)).reshape(2, -1) * np.sqrt(2)
WEIGHTS = np.outer(w,w).ravel() / np.pi


def design(index, home, away, venue, fest):
    """One row per scoring side. Positive defense lowers opposing goals."""
    n = len(index)
    X = np.zeros((2, 2*n + 3))
    X[:, -3] = 1
    X[:, -2] = [venue/2, -venue/2]
    X[:, -1] = float(fest)
    for row, (a, b) in enumerate([(home,away),(away,home)]):
        X[row, index[a]] = 1
        X[row, n+index[b]] = -1
    return X


def distribution(mu, covariance):
    """Integrate score probabilities, retaining at least 1 - 1e-10 mass."""
    rates = np.exp(mu[:, None] + np.linalg.cholesky(covariance) @ NODES)
    term = np.exp(-rates)
    probs = [term]
    mass = term.copy()
    while np.min(mass @ WEIGHTS) < 1-1e-10:
        term = term * rates / len(probs)
        probs.append(term)
        mass += term
        if len(probs)>300:
            raise ValueError("Check goal rates")
    a,b = np.stack(probs, axis=1)
    joint = (a*WEIGHTS) @ b.T
    joint /= joint.sum()
    return joint, np.exp(mu + np.diag(covariance)/2)


@dataclass
class Model:
    index: dict
    mode: np.ndarray
    covariance: np.ndarray

    def predict(self, team, opponent, venue=0, fest=False):
        if team == opponent or venue not in (-1,0,1):
            raise ValueError("Choose distinct teams and a valid venue")
        X = design(self.index, team, opponent, venue, fest)
        joint, goals = distribution(X @ self.mode, X @ self.covariance @ X.T)
        i,j = np.unravel_index(joint.argmax(), joint.shape)
        return dict(win=float(np.tril(joint,-1).sum()), draw=float(joint.trace()),
                    loss=float(np.triu(joint,1).sum()), gf=float(goals[0]), ga=float(goals[1]),
                    mode=f"{i}–{j}", mode_p=float(joint[i,j]))

    def strengths(self, draws=12000):
        n = len(self.index)
        attack = self.mode[:n]
        defense = self.mode[n:2*n]
        net = attack + defense
        # Draw jointly to retain dependence between teams on the same schedule.
        rng = np.random.default_rng(20261213)
        sample = self.mode[:,None] + np.linalg.cholesky(self.covariance) @ rng.normal(
            size=(len(self.mode), draws))
        ranks = 1 + (-(sample[:n] + sample[n:2*n])).argsort(axis=0).argsort(axis=0)
        bands = np.quantile(ranks,[.1,.9],axis=1,method='nearest')
        def order(z):
            return (-z).argsort().argsort()+1
        overall, att, de = map(order, (net,attack,defense))
        return {name:dict(bayes=int(overall[i]), low=int(bands[0,i]), high=int(bands[1,i]),
                          attack=int(att[i]), defense=int(de[i]),
                          scored_index=round(100*np.exp(attack[i]-attack.mean()),1),
                          conceded_index=round(100*np.exp(defense.mean()-defense[i]),1))
                for name,i in self.index.items()}


def fit(games, sd=.50):
    names = sorted({t for g in games for t in (g.home,g.away)})
    index = {name:i for i,name in enumerate(names)}
    if not names:
        raise ValueError("No prior games")
    X = np.vstack([design(index,g.home,g.away,int(g.venue_type=='home'),g.competition=='Fest')
                   for g in games])
    goals = np.array([(g.home_goals,g.away_goals) for g in games]).ravel()
    prior = np.zeros(X.shape[1])
    prior[-3] = log(2)
    precision = np.full(len(prior), 1/sd**2)
    precision[-3:] = 1 / np.square([.4,.20,.25])
    beta = prior.copy()

    def objective(b):
        eta = X @ b
        return np.sum(np.exp(eta)-goals*eta) + .5 * precision @ ((b-prior)**2)

    # Damped Newton steps on the strictly convex negative log posterior.
    for _ in range(50):
        rate = np.exp(X @ beta)
        gradient = X.T @ (rate-goals) + precision*(beta-prior)
        H = X.T @ (X*rate[:,None]) + np.diag(precision)
        step = np.linalg.solve(H, gradient)
        if np.max(np.abs(step)) < 1e-7:
            return Model(index, beta, np.linalg.inv(H))
        fraction = 1.
        while objective(beta-fraction*step) > objective(beta)+1e-10:
            fraction *= .5
            if fraction < 1e-9:
                raise ArithmeticError("Newton step failed")
        beta -= fraction*step
    raise ArithmeticError("Posterior fit did not converge")
