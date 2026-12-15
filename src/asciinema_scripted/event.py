import dataclasses
import enum
import sys

if sys.version_info >= (3, 12):
    from typing import override
else:
    from typing_extensions import override


class TimeScale(enum.StrEnum):
    """
    Define the time scales used in version of the asciicast file format.
    """

    RELATIVE = 'relative'
    """
    Event times are measured from the previous event (in seconds).
    """

    ABSOLUTE = 'absolute'
    """
    Event times are measured from the beginning of the recording (in seconds).
    """


@dataclasses.dataclass
class Event:
    time: float

    def as_data(self) -> list[float | str] | None:
        raise NotImplementedError()


def absolute_to_relative_time(events: list[Event]) -> list[Event]:
    new_events = [event for event in events]
    prev_time: float = 0.0

    for ix in range(len(new_events)):
        abs_time = new_events[ix].time
        rel_time = abs_time - prev_time
        new_events[ix].time = rel_time
        prev_time = abs_time

    return new_events


def relative_to_absolute_time(events: list[Event]) -> list[Event]:
    new_events = [event for event in events]
    delta: float = 0.0

    for ix in range(len(new_events)):
        rel_time = new_events[ix].time
        new_events[ix].time += delta
        delta += rel_time

    return new_events


def merge_events(
    time_scale: TimeScale, orig_events: list[Event], new_events: list[Event]
) -> list[Event]:
    """
    Merge new events into an existing sequence of events.

    :param time_scale: The time scale used in the existing sequence of events.
    :param orig_events: The existing sequence of events.
    :param new_events: The new events to merge into `orig_events`; this
        sequence **must use absolute time**.
    """

    # Ensure that the original events use absolute time.
    match time_scale:
        case TimeScale.ABSOLUTE:
            pass
        case TimeScale.RELATIVE:
            orig_events = relative_to_absolute_time(orig_events)

    events_out = []
    while orig_events or new_events:
        if not new_events:
            # No more new events, add all remaining original events.
            for orig_event in orig_events:
                events_out.append(orig_event)
            orig_events = []
        elif not orig_events:
            # No more original events, add all remaining new events.
            for new_event in new_events:
                events_out.append(new_event)
            new_events = []
        else:
            # We have an event in each sequence, so we must decide which one
            # comes first, and insert that event.

            # We converted the original event sequence to use absolute time.
            next_orig = orig_events[0]
            t_orig = next_orig.time

            # The new event sequence uses absolute time.
            next_new = new_events[0]
            t_new = next_new.time

            if t_new < t_orig:
                # The new event comes first.
                events_out.append(next_new)
                new_events = new_events[1:]
            else:
                # The original event comes first.
                events_out.append(next_orig)
                orig_events = orig_events[1:]

    # Convert to the desired output time scale.
    match time_scale:
        case TimeScale.ABSOLUTE:
            pass
        case TimeScale.RELATIVE:
            events_out = absolute_to_relative_time(events_out)

    return events_out


@dataclasses.dataclass
class OutputEvent(Event):
    data: str

    @override
    def as_data(self) -> list[float | str] | None:
        return [self.time, 'o', self.data]


@dataclasses.dataclass
class InputEvent(Event):
    data: str

    @override
    def as_data(self) -> list[float | str] | None:
        return [self.time, 'i', self.data]


@dataclasses.dataclass
class MarkerEvent(Event):
    label: str

    @override
    def as_data(self) -> list[float | str] | None:
        return [self.time, 'm', self.label]


@dataclasses.dataclass
class CommentEvent(Event):
    """
    An event that updates the text in the GNU screen status bar.

    This is not a valid asciinema event, and must be converted into a valid
    output event (e.g., by using :class:`CommentFilter`).
    """

    top: bool
    comment: str

    @override
    def as_data(self) -> list[float | str] | None:
        raise ValueError('Comment events must be filtered')


@dataclasses.dataclass
class ResizeEvent(Event):
    columns: int
    rows: int

    @override
    def as_data(self) -> list[float | str] | None:
        return [self.time, 'r', f'{self.columns}x{self.rows}']


@dataclasses.dataclass
class ExitEvent(Event):
    status: str

    @override
    def as_data(self) -> list[float | str] | None:
        return [self.time, 'x', self.status]
