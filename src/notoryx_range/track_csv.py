"""CSV interchange for validated RANGE GPS route tracks."""
import csv
import io
from datetime import datetime
from .tracks import RouteTrack, TrackPoint

_FIELDS=("route_id","recorded_at","latitude","longitude","altitude_m","accuracy_m")

def track_to_csv(track: RouteTrack) -> str:
    """Serialize a route with stable columns and LF line endings."""
    if not isinstance(track,RouteTrack): raise ValueError("track must be a RouteTrack")
    output=io.StringIO(newline="")
    writer=csv.DictWriter(output,fieldnames=_FIELDS,lineterminator="\n")
    writer.writeheader()
    for p in track.points:
        writer.writerow({"route_id":track.route_id,"recorded_at":p.recorded_at.isoformat(),"latitude":p.latitude,"longitude":p.longitude,"altitude_m":"" if p.altitude_m is None else p.altitude_m,"accuracy_m":"" if p.accuracy_m is None else p.accuracy_m})
    return output.getvalue()

def track_from_csv(payload: str) -> RouteTrack:
    """Parse CSV; blank optional telemetry remains unavailable."""
    if not isinstance(payload,str): raise ValueError("CSV payload must be a string")
    try:
        reader=csv.DictReader(io.StringIO(payload,newline=""))
        if reader.fieldnames is None or not set(_FIELDS).issubset(reader.fieldnames):
            raise ValueError("CSV is missing required route track columns")
        points=[]; route_ids=set()
        for line,row in enumerate(reader,start=2):
            if None in row or any(row.get(k) is None for k in _FIELDS):
                raise ValueError(f"CSV line {line}: malformed row")
            rid=row["route_id"]
            if not rid or not rid.strip(): raise ValueError(f"CSV line {line}: route_id is required")
            route_ids.add(rid)
            try:
                stamp=datetime.fromisoformat(row["recorded_at"].replace("Z","+00:00"))
                lat=float(row["latitude"]); lon=float(row["longitude"])
                alt=float(row["altitude_m"]) if row["altitude_m"].strip() else None
                acc=float(row["accuracy_m"]) if row["accuracy_m"].strip() else None
                points.append(TrackPoint(stamp,lat,lon,alt,acc))
            except (TypeError,ValueError) as exc:
                raise ValueError(f"CSV line {line}: invalid timestamp or GPS value") from exc
        if not points: raise ValueError("CSV must contain at least one route point")
        if len(route_ids)!=1: raise ValueError("CSV rows must contain exactly one consistent route_id")
        return RouteTrack(next(iter(route_ids)),tuple(points))
    except csv.Error as exc:
        raise ValueError("CSV payload is malformed") from exc
