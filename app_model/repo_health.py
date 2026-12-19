"""
repo_health.py - A health score (0-100) for each GitHub repository.

Three things are compared across all repositories:
  popularity  - stars (more is better)
  engagement  - forks (more is better)
  maintenance - open issues per star (fewer is better)
Each is turned into a percentile (0-100), then combined using weights.
"""

REQUIRED_COLUMNS = ("stargazers_count", "forks_count", "open_issues_count")
HEALTHY_FROM = 70
WATCH_FROM = 40


class RepoHealth:
    """Scores repositories. The weights say how much each part matters."""

    def __init__(self, popularity=0.4, engagement=0.3, maintenance=0.3):
        """Keep the weights, rescaled so they add up to 1."""
        weights = {"popularity": popularity, "engagement": engagement, "maintenance": maintenance}
        total = sum(weights.values())
        if min(weights.values()) < 0 or total <= 0:
            raise ValueError("Weights must not be negative, and at least one must be above 0.")
        self.weights = {name: value / total for name, value in weights.items()}

    @staticmethod
    def label_for(score):
        """Turn a score into a label."""
        if score >= HEALTHY_FROM:
            return "Healthy"
        if score >= WATCH_FROM:
            return "Watch"
        return "Needs attention"

    def score(self, df):
        """Return a copy of the table with popularity, engagement, maintenance, health_score and health_label."""
        missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
        if missing:
            raise ValueError(f"Missing columns: {', '.join(missing)}")

        result = df.copy()
        stars = result["stargazers_count"].fillna(0)
        forks = result["forks_count"].fillna(0)
        issues = result["open_issues_count"].fillna(0)

        # rank(pct=True) gives each repository its place from 0 to 1 among all the others
        result["popularity"] = stars.rank(pct=True) * 100
        result["engagement"] = forks.rank(pct=True) * 100
        # issues per star: the repository with the FEWEST gets the best rank (ascending=False)
        result["maintenance"] = (issues / (stars + 1)).rank(pct=True, ascending=False) * 100

        result["health_score"] = sum(result[name] * weight for name, weight in self.weights.items()).round(1)
        result["health_label"] = result["health_score"].map(self.label_for)
        return result