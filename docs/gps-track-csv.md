# GPS track CSV interchange

Use track_to_csv and track_from_csv for spreadsheet-friendly route interchange.
The stable columns are route_id, recorded_at, latitude, longitude, altitude_m,
and accuracy_m. Timestamps must be ISO-8601 and timezone-aware. Coordinates are
validated by the shared TrackPoint model. Blank altitude and accuracy cells
remain unavailable; they are never replaced with zero. Every row must use the
same non-empty route ID. Empty data files are rejected because they cannot
establish a route in this row-oriented format.

CSV export preserves recorded values. It does not smooth tracks, interpolate
missing fixes, or snap coordinates to roads.
