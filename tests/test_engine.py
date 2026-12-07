from sim.engine import Engine

def test_events_fire_in_time_order():
    e, log = Engine(), []
    e.schedule(5, log.append, "c")
    e.schedule(1, log.append, "a")
    e.schedule(3, log.append, "b")
    e.run()
    assert log == ["a", "b", "c"] and e.now == 5

def test_ties_fire_in_schedule_order():
    e, log = Engine(), []
    e.schedule(2, log.append, "first")
    e.schedule(2, log.append, "second")
    e.run()
    assert log == ["first", "second"]

def test_cancel_and_until():
    e, log = Engine(), []
    ev = e.schedule(1, log.append, "x")
    ev.cancel()
    e.schedule(10, log.append, "late")
    e.run(until=5)
    assert log == [] and e.now == 5