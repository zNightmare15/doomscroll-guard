"""Stateful timer for debouncing phone detection and triggering alerts."""

from dataclasses import dataclass
from enum import Enum


class FocusState(Enum):
    FOCUSED = "focused"
    DISTRACTED = "distracted"
    ALERTING = "alerting"


@dataclass
class TrackerStatus:
    state: FocusState
    elapsed_distracted: float
    should_alert: bool


class FocusTracker:
    """Tracks continuous phone presence with false-positive and grace filtering."""

    def __init__(
        self,
        threshold_seconds: float = 1.0,
        cooldown_seconds: float = 5.0,
        grace_seconds: float = 1.2,
        confirm_frames: int = 4,
    ) -> None:
        if threshold_seconds <= 0:
            raise ValueError("threshold_seconds must be positive")
        if cooldown_seconds < 0:
            raise ValueError("cooldown_seconds cannot be negative")
        if grace_seconds < 0:
            raise ValueError("grace_seconds cannot be negative")
        if confirm_frames < 1:
            raise ValueError("confirm_frames must be at least 1")

        self.threshold_seconds = threshold_seconds
        self.cooldown_seconds = cooldown_seconds
        self.grace_seconds = grace_seconds
        self.confirm_frames = confirm_frames
        self._streak = 0
        self._distracted_since: float | None = None
        self._last_seen_at: float | None = None
        self._last_alert_at: float | None = None

    def update(self, phone_detected: bool, now: float) -> TrackerStatus:
        """Advance state with the latest detection flag and monotonic timestamp."""
        self._streak = self._streak + 1 if phone_detected else 0

        if self._distracted_since is None:
            if self._streak < self.confirm_frames:
                return TrackerStatus(
                    state=FocusState.FOCUSED,
                    elapsed_distracted=0.0,
                    should_alert=False,
                )
            self._distracted_since = now
            self._last_seen_at = now
        elif phone_detected:
            self._last_seen_at = now
        elif self._last_seen_at is None or (now - self._last_seen_at) >= self.grace_seconds:
            self._distracted_since = None
            self._last_seen_at = None
            return TrackerStatus(
                state=FocusState.FOCUSED,
                elapsed_distracted=0.0,
                should_alert=False,
            )

        elapsed = max(0.0, now - self._distracted_since)
        if elapsed < self.threshold_seconds:
            return TrackerStatus(
                state=FocusState.DISTRACTED,
                elapsed_distracted=elapsed,
                should_alert=False,
            )

        should_alert = (
            self._last_alert_at is None
            or (now - self._last_alert_at) >= self.cooldown_seconds
        )
        if should_alert:
            self._last_alert_at = now

        return TrackerStatus(
            state=FocusState.ALERTING,
            elapsed_distracted=elapsed,
            should_alert=should_alert,
        )
