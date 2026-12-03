class FocusTracker:
    def __init__(self, threshold=2.0, cooldown=5.0, grace=1.2, confirm_frames=4):
        self.threshold = threshold
        self.cooldown = cooldown
        self.grace = grace
        self.confirm_frames = confirm_frames

        self.hit_streak = 0
        self.started_at = None
        self.last_seen = None
        self.last_alert = None

    def update(self, phone_visible, now):
        self.hit_streak = self.hit_streak + 1 if phone_visible else 0

        # wait for a few hits in a row so random glitches dont start the timer
        if self.started_at is None:
            if self.hit_streak < self.confirm_frames:
                return "focused", 0.0, False
            self.started_at = now
            self.last_seen = now
        elif phone_visible:
            self.last_seen = now
        elif (now - self.last_seen) >= self.grace:
            # give it a second in case the phone blurs while moving
            self.started_at = None
            self.last_seen = None
            return "focused", 0.0, False

        elapsed = max(0.0, now - self.started_at)
        if elapsed < self.threshold:
            return "distracted", elapsed, False

        trigger = self.last_alert is None or (now - self.last_alert) >= self.cooldown
        if trigger:
            self.last_alert = now

        return "alert", elapsed, trigger
