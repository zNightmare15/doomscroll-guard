import pytest

from tracker import FocusTracker


def test_stays_focused_without_phone():
    t = FocusTracker(threshold=2.0, cooldown=5.0, grace=1.2)
    state, elapsed, alert = t.update(False, 1.0)
    assert state == "focused"
    assert elapsed == 0.0
    assert alert is False


def test_ignores_single_frame_glitches():
    t = FocusTracker(threshold=2.0, cooldown=5.0, grace=1.2, confirm_frames=4)
    assert t.update(True, 0.0)[0] == "focused"
    assert t.update(True, 0.1)[0] == "focused"
    assert t.update(False, 0.2)[0] == "focused"

    for ts in (1.0, 1.1, 1.2):
        assert t.update(True, ts)[0] == "focused"
    assert t.update(True, 1.3)[0] == "distracted"


def test_keeps_timer_during_brief_blur():
    t = FocusTracker(threshold=5.0, cooldown=5.0, grace=1.2, confirm_frames=1)
    t.update(True, 10.0)
    t.update(True, 14.0)

    state, elapsed, _ = t.update(False, 14.8)
    assert state == "distracted"
    assert elapsed == pytest.approx(4.8)

    state, elapsed, _ = t.update(False, 15.3)
    assert state == "focused"
    assert elapsed == 0.0


def test_triggers_alert_and_cooldown():
    t = FocusTracker(threshold=2.0, cooldown=5.0, grace=1.2, confirm_frames=1)
    t.update(True, 0.0)

    state, _, alert = t.update(True, 2.0)
    assert state == "alert"
    assert alert is True

    state, _, alert = t.update(True, 4.0)
    assert state == "alert"
    assert alert is False

    state, _, alert = t.update(True, 7.0)
    assert state == "alert"
    assert alert is True
