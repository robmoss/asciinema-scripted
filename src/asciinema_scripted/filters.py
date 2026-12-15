import dataclasses
import re
import sys

if sys.version_info >= (3, 12):
    from typing import override
else:
    from typing_extensions import override

from .cast import (
    Filter,
    HeaderDict,
    asciicast_terminal_height,
    asciicast_terminal_width,
)
from .event import Event, OutputEvent, MarkerEvent, CommentEvent


@dataclasses.dataclass
class RegexReplacementFilter(Filter):
    regex: str
    replacement: str

    def modify_event(self, event: Event) -> Event:
        if isinstance(event, OutputEvent):
            new_data = re.sub(self.regex, self.replacement, event.data)
            return dataclasses.replace(event, data=new_data)
        else:
            return event

    @override
    def apply(self, header: HeaderDict, events: list[Event]) -> list[Event]:
        new_events = [self.modify_event(event) for event in events]
        return new_events


@dataclasses.dataclass
class StartMarkerFilter(Filter):
    start_label: str

    @override
    def apply(self, header: HeaderDict, events: list[Event]) -> list[Event]:
        new_events = []
        started = False
        for event in events:
            if started:
                new_events.append(event)
            elif isinstance(event, MarkerEvent):
                if event.label == self.start_label:
                    started = True
        return new_events


@dataclasses.dataclass
class EndMarkerFilter(Filter):
    end_label: str

    @override
    def apply(self, header: HeaderDict, events: list[Event]) -> list[Event]:
        new_events: list[Event] = []
        for event in events:
            if isinstance(event, MarkerEvent):
                if event.label == self.end_label:
                    break
            new_events.append(event)
        return new_events


@dataclasses.dataclass
class CommentFilter(Filter):
    def modify_event(
        self, event: Event, num_cols: int, num_rows: int
    ) -> Event:
        if not isinstance(event, CommentEvent):
            return event
        if event.top:
            line_num = 1
        else:
            line_num = num_rows
        # NOTE: display comments with reversed foreground/background colours.
        rev_start = '\u001b[7m'
        rev_end = '\u001b[m'
        comment = f'{rev_start}{event.comment:^{num_cols}}{rev_end}'
        data = f'\u001b[s\u001b[{line_num};1H{comment}\u001b[u'
        return OutputEvent(event.time, data)

    @override
    def apply(self, header: HeaderDict, events: list[Event]) -> list[Event]:
        w = asciicast_terminal_width(header)
        h = asciicast_terminal_height(header)
        new_events = [self.modify_event(event, w, h) for event in events]
        return new_events
