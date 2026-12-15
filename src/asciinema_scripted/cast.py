"""
Provide wrapper classes for the asciinema file format (version 2).
"""

from __future__ import annotations

import dataclasses

import json
import re
from pathlib import Path
from typing import Any, Self, TypeAlias

from .event import (
    TimeScale,
    Event,
    InputEvent,
    OutputEvent,
    MarkerEvent,
    ResizeEvent,
    ExitEvent,
    merge_events,
)

# NOTE: The type statement was added in Python 3.12 and is a syntax error when
# using Python 3.11 or older.
# type HeaderValue = str | int | float | dict[str, HeaderValue]
# type HeaderDict = dict[str, HeaderValue]

HeaderValue: TypeAlias = str | int | float | dict[str, 'HeaderValue']
HeaderDict: TypeAlias = dict[str, HeaderValue]


def asciicast_version(header: HeaderDict) -> int:
    """
    Return the file format version number from an asciicast file header.

    :param header: The parsed header dictionary.
    :raises: ValueError if the version number is undefined or invalid.
    """
    if 'version' not in header:
        raise ValueError('File format version not found in header')
    value = header['version']
    if not isinstance(value, int):
        raise ValueError(f'File format version is not an integer: {value}')
    return value


def asciicast_time_scale(header: HeaderDict) -> TimeScale:
    """
    Return the time scale used to define the time associated with an event in
    an asciicast event stream.

    :param header: The parsed header dictionary.
    :raises: ValueError if asciicast version number cannot be identified, or
        is invalid.
    """
    version = asciicast_version(header)
    if version == 2:
        return TimeScale.ABSOLUTE
    elif version == 3:
        return TimeScale.RELATIVE
    else:
        raise ValueError(f'Unsupported asciicast version: {version}')


def asciicast_terminal_width(header: HeaderDict) -> int:
    """
    Return the terminal width for an asciicast recording.

    :param header: The parsed header dictionary.
    :raises: ValueError if the width cannot be identified, or is invalid.
    """
    version = asciicast_version(header)
    if version == 2:
        if 'width' not in header:
            raise ValueError('Terminal width not defined')
        width = header['width']
    elif version == 3:
        if 'term' not in header:
            raise ValueError('Terminal width not defined')
        term = header['term']
        if not isinstance(term, dict):
            raise ValueError('Terminal width not defined')
        if 'cols' not in term:
            raise ValueError('Terminal width not defined')
        width = term['cols']
    else:
        raise ValueError(f'Unsupported asciicast version: {version}')

    if not isinstance(width, int):
        raise ValueError(f'Invalid terminal width: {width}')

    return width


def asciicast_terminal_height(header: HeaderDict) -> int:
    """
    Return the terminal height for an asciicast recording.

    :param header: The parsed header dictionary.
    :raises: ValueError if the height cannot be identified, or is invalid.
    """
    version = asciicast_version(header)
    if version == 2:
        if 'height' not in header:
            raise ValueError('Terminal height not defined')
        height = header['width']
    elif version == 3:
        if 'term' not in header:
            raise ValueError('Terminal height not defined')
        term = header['term']
        if not isinstance(term, dict):
            raise ValueError('Terminal height not defined')
        if 'rows' not in term:
            raise ValueError('Terminal height not defined')
        height = term['rows']
    else:
        raise ValueError(f'Unsupported asciicast version: {version}')

    if not isinstance(height, int):
        raise ValueError(f'Invalid terminal height: {height}')

    return height


@dataclasses.dataclass
class Filter:
    filter_id: str = dataclasses.field(init=False)

    def __post_init__(self) -> None:
        self.filter_id = self.__class__.__name__

    def apply(self, header: HeaderDict, events: list[Event]) -> list[Event]:
        raise NotImplementedError()


@dataclasses.dataclass
class AsciiCast:
    """
    An asciinema screencast.
    """

    header: HeaderDict
    time_scale: TimeScale
    events: list[Event]

    def filter_events(self, filters: list[Filter]) -> Self:
        event_list = self.events
        for event_filter in filters:
            event_list = event_filter.apply(self.header, event_list)
        return dataclasses.replace(self, events=event_list)

    def insert_events(self, events: list[Event]) -> Self:
        new_events = merge_events(self.time_scale, self.events, events)
        return dataclasses.replace(self, events=new_events)

    @staticmethod
    def load(cast_file: str | Path) -> AsciiCast:
        """
        Load an asciinema screencast from ``cast_file``.
        """
        with open(cast_file) as f:
            data = [json.loads(line) for line in f]
        return parse_cast(data)

    def to_lines(self) -> list[str]:
        event_records = [event.as_data() for event in self.events]
        records = [self.header] + event_records
        return [json.dumps(record) for record in records]

    def save(self, cast_file: str | Path) -> None:
        """
        Save this asciinema screencast to ``cast_file``.
        """
        # NOTE: when saving, each item (header / event) must be a single line.
        lines = self.to_lines()
        with open(cast_file, 'w') as f:
            for line in lines:
                f.write(f'{line}\n')


def parse_cast(data: list[dict[str, Any]]) -> AsciiCast:
    if isinstance(data[0], dict):
        try:
            header: HeaderDict = data[0]
        except TypeError as e:
            raise ValueError('Invalid header data') from e
        time_scale = asciicast_time_scale(header)
    else:
        raise ValueError('Missing asciicast header')
    events: list[Event] = []
    resize_re = re.compile(r'^([0-9]+)x([0-9]+)$')
    for ix, line in enumerate(data[1:]):
        if not (isinstance(line, list) and len(line) == 3):
            raise ValueError(f'Invalid event on line {ix + 1}')
        time_str = line[0]
        event_code = line[1]
        data = line[2]
        try:
            time = float(time_str)
        except ValueError as e:
            raise ValueError(
                'Invalid event time {time_str} on line {ix + 1}'
            ) from e
        if event_code == 'o':
            event = OutputEvent(time, data)
        elif event_code == 'i':
            event = InputEvent(time, data)
        elif event_code == 'r':
            m = resize_re.match(data)
            if m is None:
                raise ValueError(
                    f'Invalid resize data {data} on line {ix + 1}'
                )
            cols = int(m.group(1))
            rows = int(m.group(2))
            event = ResizeEvent(time, columns=cols, rows=rows)
        elif event_code == 'm':
            event = MarkerEvent(time, data)
        elif event_code == 'x':
            event = ExitEvent(time, data)
        else:
            raise ValueError(
                f'Invalid event code {event_code} on line {ix + 1}'
            )
        events.append(event)
    return AsciiCast(header=header, time_scale=time_scale, events=events)
