# Owner: Rahma
from scheduler import Scheduler


def test_events_fire_in_time_order():
    s, log = Scheduler(), []
    s.schedule(5, log.append, "c")
    s.schedule(1, log.append, "a")
    s.schedule(3, log.append, "b")
    s.run()
    assert log == ["a", "b", "c"] and s.current_time == 5


def test_ties_fire_in_schedule_order():
    s, log = Scheduler(), []
    s.schedule(2, log.append, "first")
    s.schedule(2, log.append, "second")
    s.run()
    assert log == ["first", "second"]


def test_cancel_and_until():
    s, log = Scheduler(), []
    ev = s.schedule(1, log.append, "x")
    ev.cancel()
    s.schedule(10, log.append, "late")
    s.run(until=5)
    assert log == [] and s.current_time == 5
