# Combined field report

The field_markdown_report function renders the session report together with
optional packet lifecycle events and optional GPS route evidence. The sections
remain separate: delivery and latency summaries originate in session
observations, execution counts originate in explicit packet events, and route
distance is derived only from recorded GPS fixes.

Omitted inputs are marked Not supplied. An empty route reports zero recorded
fixes and zero distance, with no first or last fix. The report does not infer
packet coordinates from a nearby GPS point or treat route samples as proof of
transmission location. Route distance sums consecutive fixes without
interpolating gaps. Software validation does not establish real-world RF
performance.
