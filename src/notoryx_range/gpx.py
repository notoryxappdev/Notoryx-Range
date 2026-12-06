"""GPX 1.1 interchange for RANGE GPS route tracks."""
from datetime import datetime
from xml.etree import ElementTree as ET

from .tracks import RouteTrack, TrackPoint

_NS = "http://www.topografix.com/GPX/1/1"
ET.register_namespace("", _NS)


def track_to_gpx(track: RouteTrack) -> str:
    """Serialize a route as a GPX 1.1 track with recorded timestamps."""
    if not isinstance(track, RouteTrack):
        raise ValueError("track must be a RouteTrack")
    root = ET.Element(f"{{{_NS}}}gpx", {"version": "1.1", "creator": "NOTORYX RANGE"})
    trk = ET.SubElement(root, f"{{{_NS}}}trk")
    ET.SubElement(trk, f"{{{_NS}}}name").text = track.route_id
    segment = ET.SubElement(trk, f"{{{_NS}}}trkseg")
    for point in track.points:
        attrs = {"lat": str(point.latitude), "lon": str(point.longitude)}
        node = ET.SubElement(segment, f"{{{_NS}}}trkpt", attrs)
        if point.altitude_m is not None:
            ET.SubElement(node, f"{{{_NS}}}ele").text = str(point.altitude_m)
        ET.SubElement(node, f"{{{_NS}}}time").text = point.recorded_at.isoformat()
    return ET.tostring(root, encoding="unicode", xml_declaration=True)


def track_from_gpx(payload: str) -> RouteTrack:
    """Parse the first GPX track segment; malformed or untimed points are rejected."""
    if not isinstance(payload, str):
        raise ValueError("GPX payload must be a string")
    try:
        root = ET.fromstring(payload)
    except ET.ParseError as exc:
        raise ValueError("payload must contain valid GPX XML") from exc
    if root.tag != f"{{{_NS}}}gpx":
        raise ValueError("document must use the GPX 1.1 namespace")
    trk = root.find(f"{{{_NS}}}trk")
    if trk is None:
        raise ValueError("GPX document contains no track")
    name = trk.findtext(f"{{{_NS}}}name") or "imported-route"
    segment = trk.find(f"{{{_NS}}}trkseg")
    if segment is None:
        raise ValueError("GPX track contains no track segment")
    points = []
    for node in segment.findall(f"{{{_NS}}}trkpt"):
        try:
            latitude = float(node.attrib["lat"])
            longitude = float(node.attrib["lon"])
            timestamp = datetime.fromisoformat(node.findtext(f"{{{_NS}}}time") or "")
            altitude_text = node.findtext(f"{{{_NS}}}ele")
            altitude = float(altitude_text) if altitude_text is not None else None
            points.append(TrackPoint(timestamp, latitude, longitude, altitude_m=altitude))
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("GPX track point has invalid coordinates, time, or elevation") from exc
    return RouteTrack(name, tuple(points))
