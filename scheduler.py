"""Event scheduler / simulation clock.  Owner: <name>

The engine keeps a min-heap of future events. run() repeatedly pops the
earliest one, jumps the clock to its time, and calls its callback.
"""
import heapq
import itertools


class Event:
    """A scheduled callback. Keep the handle if you may need to cancel it."""
    __slots__ = ("time", "callback", "args", "cancelled")

    def __init__(self, time, callback, args):
        self.time = time
        self.callback = callback
        self.args = args
        self.cancelled = False

    def cancel(self):
        self.cancelled = True


class Scheduler:
    def __init__(self):
        self.current_time = 0.0             # simulation clock (ms)
        self._heap = []                     # entries: (time, seq, Event)
        self._seq = itertools.count()       # tie-breaker for equal times
        self._stopped = False
        self.events_processed = 0

    def schedule(self, delay, callback, *args):
        """Run callback(*args) `delay` ms from current time. Returns the Event."""
        if delay < 0:
            raise ValueError(f"Cannot schedule in the past (delay={delay})")
        return self.schedule_at(self.current_time + delay, callback, *args)

    def schedule_at(self, time, callback, *args):
        """Run callback(*args) at absolute time `time`. Returns the Event."""
        if time < self.current_time:
            raise ValueError(f"Cannot schedule in the past ({time} < {self.current_time})")
        ev = Event(time, callback, args)
        # seq makes equal-time events fire in the order they were scheduled,
        # and stops heapq from ever trying to compare Event objects.
        heapq.heappush(self._heap, (time, next(self._seq), ev))
        return ev

    def stop(self):
        """Call from inside a handler to end run() after the current event."""
        self._stopped = True

    def run(self, until=None):
        """Process events in time order until the heap is empty, stop() is
        called, or the next event is later than `until` (clock then = until)."""
        self._stopped = False
        while self._heap and not self._stopped:
            time, _, ev = self._heap[0]
            if until is not None and time > until:
                self.current_time = until
                return
            heapq.heappop(self._heap)
            if ev.cancelled:
                continue
            self.current_time = time                 # clock jumps to the event
            self.events_processed += 1
            ev.callback(*ev.args)
        if until is not None and not self._stopped:
            self.current_time = until
