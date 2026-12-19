"""Tests for the AI chart requests. They check the safety rules, so a bad request can never run."""

import json

import pandas as pd
import pytest

from app_model.charts import check_spec, chart_data, make_chart, split_answer


@pytest.fixture
def df():
    """A small made-up set of repositories."""
    return pd.DataFrame(
        {
            "row_id": [1, 2, 3, 4],
            "name": ["a", "b", "c", "d"],
            "language": ["Python", "Python", "C", None],
            "stargazers_count": [10, 30, 5, 1],
            "created_at": ["2020-05-01T00:00:00Z", "2020-06-01T00:00:00Z", "2021-01-01T00:00:00Z", "bad date"],
        }
    )


GOOD = {"chart_type": "bar", "x": "language", "y": "count", "agg": "count", "top_n": 10, "title": "T"}


def test_chart_block_is_separated_from_the_text():
    """The sentence is kept and the chart request is taken out of it."""
    text, raw = split_answer('Here you go.\n```chart\n{"x": "language"}\n```')
    assert text == "Here you go."
    assert json.loads(raw) == {"x": "language"}


def test_answer_without_a_chart_is_unchanged():
    """A normal answer has no chart request."""
    assert split_answer("Just text.") == ("Just text.", None)


def test_good_request_is_accepted(df):
    """A request using real columns is cleaned and returned."""
    assert check_spec(GOOD, df)["x"] == "language"


@pytest.mark.parametrize(
    "change",
    [
        {"chart_type": "3d-donut"},          # not an allowed chart
        {"x": "password_hash"},              # not a real column
        {"agg": "delete"},                   # not an allowed calculation
        {"agg": "sum", "y": "name"},         # sum needs a number column
        {"top_n": "lots"},                   # not a number
    ],
)
def test_bad_requests_are_refused(df, change):
    """Anything outside the allowed lists is refused, never run."""
    with pytest.raises(ValueError):
        check_spec({**GOOD, **change}, df)


def test_request_that_is_not_a_dictionary_is_refused(df):
    """A list or text is refused."""
    with pytest.raises(ValueError):
        check_spec(["bar"], df)


def test_top_n_is_kept_in_range(df):
    """Edge case: a huge or tiny number is pulled back to a readable size."""
    assert check_spec({**GOOD, "top_n": 500}, df)["top_n"] == 20
    assert check_spec({**GOOD, "top_n": 0}, df)["top_n"] == 3


def test_counts_per_language_include_unknown(df):
    """Repositories with no language are counted as Unknown."""
    data = chart_data(check_spec(GOOD, df), df)
    assert data.to_dict() == {"Python": 2, "C": 1, "Unknown": 1}


def test_sum_of_stars_per_language(df):
    """A sum uses the chosen number column."""
    spec = check_spec({**GOOD, "y": "stargazers_count", "agg": "sum"}, df)
    assert chart_data(spec, df)["Python"] == 40


def test_line_chart_by_year_is_in_order_and_skips_bad_dates(df):
    """Edge case: created_year is built from created_at; the bad date is left out."""
    spec = check_spec({**GOOD, "chart_type": "line", "x": "created_year"}, df)
    assert chart_data(spec, df).to_dict() == {2020: 2, 2021: 1}


def test_broken_json_is_refused(df):
    """Text that is not JSON gives a friendly error."""
    with pytest.raises(ValueError):
        make_chart("{not json", df)