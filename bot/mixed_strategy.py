"""Mixed strategy sampler: sample actions from probability distributions."""
import random


def sample_action(actions: dict[str, float], deterministic: bool = False) -> str:
    """Sample an action from a probability distribution.

    Args:
        actions: Map of action name to probability, e.g. {"raise": 0.8, "call": 0.2}.
        deterministic: If True, return the max-probability action (for testing).

    Returns:
        The sampled action name.
    """
    if not actions:
        raise ValueError("Empty action distribution")

    if deterministic:
        return max(actions, key=lambda k: actions[k])

    names = list(actions.keys())
    weights = list(actions.values())
    return random.choices(names, weights=weights, k=1)[0]


def validate_distribution(actions: dict[str, float], tolerance: float = 0.05) -> bool:
    """Check if probabilities sum to approximately 1.0."""
    total = sum(actions.values())
    return abs(total - 1.0) <= tolerance
