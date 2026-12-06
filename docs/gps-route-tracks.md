# RANGE GPS route tracks

RouteTrack stores timestamped GPS fixes with latitude, longitude, and optional altitude and reported accuracy. Coordinates and timestamps are validated.

`route_distance_m(track)` sums great-circle surface distances between consecutive recorded fixes using the mean Earth radius. It does not include altitude, interpolate missing fixes, correct GPS drift, or claim road/path distance. Sparse or inaccurate GPS fixes can overstate or understate actual travel.

The route model is separate from packet observations. A GPS fix does not imply that a packet was transmitted, received, or located at that exact point unless a collector explicitly correlates those records.
