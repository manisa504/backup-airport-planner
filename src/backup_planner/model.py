"""The three methods. Each one gives the chance that the weather falls below the planning limit around the arrival."""
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .cases import FACTS, GUIDANCE, LAMP, OPEN

SEED = 20270107


def trees(**settings):
    return HistGradientBoostingClassifier(**{"max_iter": 600, "learning_rate": 0.04, "max_leaf_nodes": 31, "min_samples_leaf": 300, "l2_regularization": 5, "categorical_features": [0], "early_stopping": False, "random_state": SEED, **settings})


class Forecast:
    """A logistic model on the numbers that a dispatcher reads first."""

    def _x(self, d):
        log = lambda c: np.log(d[c].fillna(OPEN).clip(100, OPEN))
        return np.c_[log("forecast_ceiling"), log("forecast_cloud"), log("ceiling_now"), d.visibility_now.fillna(10), d.spread_now.fillna(15), d.lead]

    def fit(self, d):
        self.m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(self._x(d), d.bad)
        return self

    def chance(self, d):
        return self.m.predict_proba(self._x(d))[:, 1]


class Trees:
    def __init__(self, facts, **settings):
        self.facts, self.m = facts, trees(**settings)

    def fit(self, d):
        self.m.fit(d[self.facts].to_numpy(np.float32), d.bad)
        return self

    def chance(self, d):
        return self.m.predict_proba(d[self.facts].to_numpy(np.float32))[:, 1]


def methods():
    return {"forecast": Forecast(), "guidance": Trees(["airport_code", "lead"] + GUIDANCE + LAMP), "model": Trees(FACTS)}
