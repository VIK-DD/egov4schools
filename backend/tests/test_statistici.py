"""Statistics are computed from approved results, never typed in."""
from decimal import Decimal as D

import pytest

from app.statistici import Rezultat, evolutie, pozitie, statistici_sesiune


def r(inst, candidati, promovati, examen, liceu=None, raion="Chișinău", an=2025) -> Rezultat:
    return Rezultat(
        institutie_id=inst, an=an, raion=raion, candidati=D(candidati), promovati=D(promovati),
        respinsi=D(candidati - promovati), media_examen=None if examen is None else D(examen),
        media_liceu=None if liceu is None else D(liceu),
    )


REZULTATE = [
    r("a", 100, 90, "8.00", "8.50"),
    r("b", 50, 25, "6.00", "7.50", raion="Bălți"),
    r("c", 10, 0, None, None, raion="Bălți"),
]


def test_totals_and_pass_rate():
    s = statistici_sesiune(REZULTATE)
    assert (s["candidati"], s["promovati"], s["respinsi"], s["institutii"]) == (160, 115, 45, 3)
    assert s["rata_promovare"] == 71.88


def test_the_exam_average_is_weighted_by_candidates_and_skips_missing_averages():
    # (8 × 100 + 6 × 50) / 150
    assert statistici_sesiune(REZULTATE)["media_examen"] == 7.33


def test_the_median_is_over_institutions():
    assert statistici_sesiune(REZULTATE)["mediana_examen"] == 7.0


def test_the_national_difference_is_exam_minus_school_weighted_by_candidates():
    # (−0.5 × 100 + −1.5 × 50) / 150
    assert statistici_sesiune(REZULTATE)["diferenta"] == -0.83


def test_districts_are_counted_separately():
    assert statistici_sesiune(REZULTATE)["raioane"] == {
        "Bălți": {"institutii": 2, "candidati": 60, "promovati": 25, "rata_promovare": 41.67},
        "Chișinău": {"institutii": 1, "candidati": 100, "promovati": 90, "rata_promovare": 90.0},
    }


def test_a_session_without_school_averages_has_no_national_difference():
    s = statistici_sesiune([r("a", 10, 5, "7.00")])
    assert s["diferenta"] is None


@pytest.mark.parametrize(
    ("institutie", "nationala", "asteptat"),
    [("-1.00", "-0.50", "mai_indulgent"), ("0.00", "-0.50", "mai_sever"), ("-0.45", "-0.50", "apropiat"),
     (None, "-0.50", None), ("-0.45", None, None)],
)
def test_position_against_the_national_difference_is_descriptive(institutie, nationala, asteptat):
    conv = lambda x: None if x is None else D(x)  # noqa: E731
    assert pozitie(conv(institutie), conv(nationala)) == asteptat


def test_evolution_lists_sessions_in_order():
    pe_sesiuni = {2025: statistici_sesiune(REZULTATE), 2024: statistici_sesiune([r("a", 10, 5, "7.00", an=2024)])}
    assert [(e["an"], e["candidati"]) for e in evolutie(pe_sesiuni)] == [(2024, 10), (2025, 160)]


@pytest.mark.parametrize(("institutie", "asteptat"), [("-0.60", "apropiat"), ("-0.40", "apropiat"),
                                                      ("-0.61", "mai_indulgent"), ("-0.39", "mai_sever")])
def test_a_gap_exactly_one_tenth_from_the_national_one_still_counts_as_close(institutie, asteptat):
    assert pozitie(D(institutie), D("-0.50")) == asteptat


def test_an_empty_session_has_no_rates_or_averages_rather_than_zeros():
    s = statistici_sesiune([])
    assert (s["candidati"], s["institutii"], s["raioane"]) == (0, 0, {})
    assert s["rata_promovare"] is None
    assert s["media_examen"] is None
    assert s["mediana_examen"] is None
    assert s["diferenta"] is None


def test_a_district_where_nobody_sat_the_exam_has_no_pass_rate():
    assert statistici_sesiune([r("a", 0, 0, None, raion="Taraclia")])["raioane"]["Taraclia"]["rata_promovare"] is None
