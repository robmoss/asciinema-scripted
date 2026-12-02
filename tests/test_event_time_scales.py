from collections.abc import Sequence
import numpy as np

from asciinema_scripted.event import (
    TimeScale,
    Event,
    absolute_to_relative_time,
    relative_to_absolute_time,
    merge_events,
)


def _create_events(times: Sequence[float | int]) -> list[Event]:
    return [Event(float(t)) for t in times]


def test_event_time_abs_to_rel() -> None:
    """
    Verify that absolute times are converted to appropriate relative times.
    """
    abs_times = np.array([1, 1.5, 2, 3, 5, 7.5])
    expect_rel_times = np.diff(abs_times, prepend=[0])

    abs_events = _create_events(list(abs_times))
    rel_events = absolute_to_relative_time(abs_events)
    rel_times = np.array([event.time for event in rel_events])

    assert np.allclose(rel_times, expect_rel_times)


def test_event_time_abs_to_rel_to_abs() -> None:
    """
    Verify that absolute times can be recovered through conversions.
    """
    abs_times = np.array([1, 1.5, 2, 3, 5, 7.5])

    abs_events = _create_events(list(abs_times))
    rel_events = absolute_to_relative_time(abs_events)
    new_abs_events = relative_to_absolute_time(rel_events)
    new_abs_times = np.array([event.time for event in new_abs_events])

    assert np.allclose(abs_times, new_abs_times)


def test_event_time_rel_to_abs() -> None:
    """
    Verify that relative times are converted to appropriate absolute times.
    """
    rel_times = np.array([1, 0.5, 0.5, 0.8, 0.6, 0.1, 2.5, 0.2])
    expect_abs_times = np.cumsum(rel_times)

    rel_events = _create_events(list(rel_times))
    abs_events = relative_to_absolute_time(rel_events)
    abs_times = np.array([event.time for event in abs_events])

    assert np.allclose(abs_times, expect_abs_times)


def test_event_time_rel_to_abs_to_rel() -> None:
    """
    Verify that relative times can be recovered through conversions.
    """
    rel_times = np.array([1, 0.5, 0.5, 0.8, 0.6, 0.1, 2.5, 0.2])

    rel_events = _create_events(list(rel_times))
    abs_events = relative_to_absolute_time(rel_events)
    new_rel_events = absolute_to_relative_time(abs_events)
    new_rel_times = np.array([event.time for event in new_rel_events])

    assert np.allclose(rel_times, new_rel_times)


def test_event_time_merge_abs_and_abs() -> None:
    """
    Verify that two sets of absolute time events are merged correctly.
    """
    time_scale = TimeScale.ABSOLUTE

    orig_abs_times = [1, 1.5, 2, 3, 5, 7.5]
    extra_abs_times = [1.7, 2.8, 6]
    expected_times = sorted(orig_abs_times + extra_abs_times)

    orig_events = _create_events(list(orig_abs_times))
    extra_events = _create_events(list(extra_abs_times))

    new_events = merge_events(time_scale, orig_events, extra_events)
    new_abs_times = [event.time for event in new_events]

    assert new_abs_times == expected_times


def test_event_time_merge_rel_and_abs() -> None:
    """
    Verify that relative and absolute time events are merged correctly.
    """
    time_scale = TimeScale.RELATIVE

    orig_rel_times = [1, 0.5, 0.5, 2.1]
    extra_abs_times = [1.7, 2.8, 6]

    orig_events = _create_events(list(orig_rel_times))
    extra_events = _create_events(list(extra_abs_times))

    new_events = merge_events(time_scale, orig_events, extra_events)
    new_rel_times = np.array([event.time for event in new_events])

    expect_abs_times = sorted(
        list(np.cumsum(orig_rel_times)) + extra_abs_times
    )
    expect_rel_times = np.diff(expect_abs_times, prepend=[0])

    assert np.allclose(new_rel_times, expect_rel_times)
