"""Shared domain vocabulary — the single source of truth for the interaction
type and sentiment enums used across the REST API, the agent tools and the LLM
extraction step.

Kept here (rather than re-declared per module) so the form, the agent and the
extraction schema can never drift out of sync.
"""

# Interaction types the product understands. Tuple order is display order.
INTERACTION_TYPES = ("VISIT", "CALL", "EMAIL", "VIRTUAL", "CONFERENCE")
VALID_TYPES = frozenset(INTERACTION_TYPES)
DEFAULT_INTERACTION_TYPE = "VISIT"

# Sentiment labels produced by extraction / accepted on edit.
SENTIMENTS = ("POSITIVE", "NEUTRAL", "NEGATIVE")
VALID_SENTIMENTS = frozenset(SENTIMENTS)
DEFAULT_SENTIMENT = "NEUTRAL"

# Follow-up lifecycle states.
FOLLOWUP_STATUSES = ("PENDING", "DONE")
VALID_FOLLOWUP_STATUSES = frozenset(FOLLOWUP_STATUSES)
DEFAULT_FOLLOWUP_STATUS = "PENDING"
