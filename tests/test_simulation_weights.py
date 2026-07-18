from config.simulation_weights import (
    PHYSICAL_ATTRIBUTE_WEIGHTS, PHYSICAL_CATEGORY_WEIGHT,
    TECHNICAL_ATTRIBUTE_WEIGHTS, TECHNICAL_CATEGORY_WEIGHT,
    MENTAL_ATTRIBUTE_WEIGHTS, MENTAL_CATEGORY_WEIGHT,
    ADVANCED_ATTRIBUTE_WEIGHTS, ADVANCED_CATEGORY_WEIGHT,
    SLIDER_MODIFIER_MIN, SLIDER_MODIFIER_MAX,
)

import pytest


@pytest.mark.parametrize("weights", [
    PHYSICAL_ATTRIBUTE_WEIGHTS, TECHNICAL_ATTRIBUTE_WEIGHTS,
    MENTAL_ATTRIBUTE_WEIGHTS, ADVANCED_ATTRIBUTE_WEIGHTS,
])
def test_each_attribute_category_is_normalized(weights):
    """Each category's per-attribute weights must sum to 1.0 (a normalized
    weighted average) — documented as an invariant in simulation_weights.py's
    docstring; this pins it down so a future edit that breaks it fails loudly."""
    assert sum(weights.values()) == pytest.approx(1.0)


def test_category_weights_sum_to_one():
    assert (
        PHYSICAL_CATEGORY_WEIGHT + TECHNICAL_CATEGORY_WEIGHT
        + MENTAL_CATEGORY_WEIGHT + ADVANCED_CATEGORY_WEIGHT
    ) == pytest.approx(1.0)


def test_slider_modifier_range_is_centered_on_neutral():
    """The [MIN, MAX] range must straddle 1.0 (neutral, no effect) at the slider's
    midpoint (50) — otherwise a "balanced" 50 setting would silently buff or
    nerf every team, which isn't the intended semantics."""
    midpoint = (SLIDER_MODIFIER_MIN + SLIDER_MODIFIER_MAX) / 2
    assert midpoint == pytest.approx(1.0)
    assert SLIDER_MODIFIER_MIN < 1.0 < SLIDER_MODIFIER_MAX
