from src.visualization.inspector import ReferenceSelector


def test_exact_reference_waits_until_seen_then_falls_back():
    selector = ReferenceSelector("focus")
    assert selector.update(["other"], None) == (None, "", None)
    assert selector.update(["other", "focus"], None) == ("focus", "reference_selected", None)
    assert selector.update(["other"], None) == ("other", "reference_replaced", "focus")
    assert selector.update([], None) == (None, "reference_unavailable", "other")
    assert selector.update(["next"], None) == ("next", "reference_reacquired", None)


def test_first_av_waits_for_another_av_when_reference_exits():
    selector = ReferenceSelector("first_av")
    types = {"human": "car", "one": "av_car", "two": "av_car"}
    assert selector.update(["human", "one"], types.__getitem__)[0] == "one"
    assert selector.update(["human"], types.__getitem__)[0] is None
    assert selector.update(["human", "two"], types.__getitem__)[0] == "two"
