# Packet event and GPS correlation

The correlate_events_to_track function associates each validated packet lifecycle
event with the nearest recorded GPS fix no farther than the caller-supplied time
tolerance.

The signed offset is GPS fix timestamp minus packet event timestamp. Positive
values mean the fix was recorded after the event; negative values mean it was
recorded before. The tolerance is inclusive. Equidistant fixes select the earlier
timestamp. Events without an eligible fix remain present with no matched point
or offset. Empty tracks are valid and yield unmatched results.

This is timestamp association, not a claim of exact physical packet location.
The implementation does not interpolate positions, extrapolate routes, or
invent coordinates. Choose a tolerance appropriate to GPS sampling and device
clock behavior, and record those conditions with the field session.
