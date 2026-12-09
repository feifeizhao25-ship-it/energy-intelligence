"""EnergyIQ does not invent an external skill score.

The domestic note lives in external_benchmark.py on #286. This file is separate
so the two branches do not create the same module.
"""

NOTE = "No external benchmark is configured. No score is given."


def external_benchmark_status(market: str) -> dict:
    if market == "global":
        return {"score": None, "note": NOTE}
    return {"score": None, "note": None}
