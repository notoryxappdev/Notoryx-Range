# Collector execution

`execute_plan(collector, plan)` is the first orchestration layer between a
deterministic RANGE plan and a protocol adapter. It opens the collector with
the plan's session ID and metadata, calls `transmit` in schedule order,
validates every returned observation, and closes after a successful open.

Only observations returned by the collector are included. A transport
exception or invalid observation stops execution and propagates to the caller;
the runner does not synthesize failed packets or claim delivery. A collector
must represent an attempted but undelivered packet as an Observation with
`received=False`.

The runner is synchronous and does not yet provide retries, wall-clock pacing,
cancellation, or hardware-specific behavior. Adapters remain responsible for
transport timeouts and for translating real device responses into validated
Observation records. Software fixtures do not establish RF performance.
