"""Check the deterministic rate/delay schedule without real sleeps."""

import pytest

from scripts.shape_loopback_stream import Pacing


def test_serialization_and_propagation_are_separate():
    pacing = Pacing(kbps=128, one_way_ms=75)
    assert pacing.delivery_at(1.0, 1024) == pytest.approx(1.139)
    assert pacing.delivery_at(1.01, 1024) == pytest.approx(1.203)
    assert pacing.delivery_at(2.0, 1024) == pytest.approx(2.139)


def test_unconstrained_path_does_not_artificially_pace_bytes():
    pacing = Pacing(kbps=0, one_way_ms=0)
    assert pacing.delivery_at(1.0, 1024) == 1.0
    assert pacing.delivery_at(1.01, 10_000) == 1.01
