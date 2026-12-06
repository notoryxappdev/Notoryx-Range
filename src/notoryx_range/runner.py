"""Execute deterministic plans through a collector without inventing outcomes."""
from .collectors import Collector, CollectorCapabilities, validate_collector_observation
from .plans import TestPlan


def execute_plan(collector: Collector, plan: TestPlan) -> tuple:
    """Open a collector, execute scheduled attempts, and always close it.

    The function returns only observations actually returned by the adapter.
    A transmission exception stops the run and propagates after cleanup; partial
    observations are not silently converted into a successful result.
    """
    if not isinstance(plan, TestPlan):
        raise ValueError("plan must be a TestPlan")
    if not isinstance(collector.capabilities, CollectorCapabilities):
        raise ValueError("collector capabilities must be CollectorCapabilities")
    observations = []
    opened = False
    try:
        collector.open(session_id=plan.session_id, metadata=dict(plan.metadata))
        opened = True
        for transmission in plan.transmissions:
            observation = collector.transmit(
                sequence=transmission.sequence,
                scheduled_at=transmission.scheduled_at,
            )
            observations.append(
                validate_collector_observation(
                    observation,
                    expected_sequence=transmission.sequence,
                    scheduled_at=transmission.scheduled_at,
                )
            )
        return tuple(observations)
    finally:
        if opened:
            collector.close()
