"""Tests for the repository health score."""

import pandas as pd
import pytest

from app_model.repo_health import RepoHealth


def repos():
    """Three repositories: a strong one, a middle one and a weak one."""
    return pd.DataFrame(
        {
            "name": ["strong", "middle", "weak"],
            "stargazers_count": [1000, 100, 10],
            "forks_count": [300, 30, 3],
            "open_issues_count": [10, 20, 50],
        }
    )


def test_best_repository_scores_highest():
    """More stars, more forks and fewer issues per star gives the top score."""
    scored = RepoHealth().score(repos()).set_index("name")
    assert scored["health_score"]["strong"] > scored["health_score"]["middle"] > scored["health_score"]["weak"]


def test_scores_stay_between_0_and_100():
    """Every score and every part is on the same 0-100 scale."""
    scored = RepoHealth().score(repos())
    for column in ("popularity", "engagement", "maintenance", "health_score"):
        assert scored[column].between(0, 100).all()


def test_weights_are_rescaled_to_add_up_to_one():
    """Weights of 4, 3 and 3 behave like 0.4, 0.3 and 0.3."""
    assert sum(RepoHealth(4, 3, 3).weights.values()) == pytest.approx(1)


def test_weights_change_the_result():
    """Only caring about popularity gives the most-starred repository its popularity score."""
    scored = RepoHealth(1, 0, 0).score(repos()).set_index("name")
    assert scored["health_score"]["strong"] == scored["popularity"]["strong"].round(1)


@pytest.mark.parametrize("weights", [(0, 0, 0), (-1, 1, 1)])
def test_bad_weights_are_refused(weights):
    """Edge cases: all zero or negative weights make no sense."""
    with pytest.raises(ValueError):
        RepoHealth(*weights)


def test_missing_columns_are_reported():
    """A table without the needed columns gives a clear error."""
    with pytest.raises(ValueError):
        RepoHealth().score(pd.DataFrame({"name": ["x"]}))


def test_single_repository_does_not_crash():
    """Edge case: one repository is compared only with itself."""
    scored = RepoHealth().score(repos().head(1))
    assert scored["health_score"].iloc[0] == 100


def test_zero_stars_does_not_divide_by_zero():
    """Edge case: issues per star uses stars + 1, so 0 stars is safe."""
    table = repos()
    table.loc[0, "stargazers_count"] = 0
    assert RepoHealth().score(table)["health_score"].notna().all()


def test_labels_follow_the_thresholds():
    """70 and above is Healthy, 40 and above is Watch, below 40 needs attention."""
    assert RepoHealth.label_for(70) == "Healthy"
    assert RepoHealth.label_for(69.9) == "Watch"
    assert RepoHealth.label_for(40) == "Watch"
    assert RepoHealth.label_for(39.9) == "Needs attention"