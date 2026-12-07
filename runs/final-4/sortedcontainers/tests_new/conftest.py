"""Make property-based tests deterministic so they behave the same on every run."""
from hypothesis import HealthCheck, settings

settings.register_profile("tagent", derandomize=True, database=None, deadline=None, max_examples=150,
                          suppress_health_check=list(HealthCheck), print_blob=False)
settings.load_profile("tagent")
