"""Free text from operators is bounded before it reaches the audit trail or the public dataset."""
import pytest
from pydantic import ValidationError

from app.api.importuri import AnulareCerere
from app.api.publicari import PublicareCerere, RetragereCerere
from app.api.revizuire import CorectieCerere, DecizieCerere, InstitutieNouaCerere

LUNG = "x" * 1001


@pytest.mark.parametrize(
    "model, campuri",
    [
        (AnulareCerere, {"motiv": LUNG}),
        (RetragereCerere, {"motiv": LUNG}),
        (PublicareCerere, {"nota": LUNG}),
        (CorectieCerere, {"camp": "candidati", "valoare": "1", "motiv": LUNG}),
        (DecizieCerere, {"decizie": "exclus", "motiv": LUNG}),
    ],
)
def test_a_reason_or_note_over_1000_characters_is_refused(model, campuri):
    with pytest.raises(ValidationError):
        model.model_validate(campuri)


def test_a_reason_of_1000_characters_is_accepted():
    assert RetragereCerere.model_validate({"motiv": "x" * 1000}).motiv == "x" * 1000


@pytest.mark.parametrize("camp", ["denumire", "raion", "localitate"])
def test_a_new_institution_field_over_200_characters_is_refused(camp):
    with pytest.raises(ValidationError):
        InstitutieNouaCerere.model_validate({camp: "x" * 201})
