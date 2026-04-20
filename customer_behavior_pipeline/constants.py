"""Domain vocabulary shared across the pipeline."""

SIGNED_UP = "signed_up"
ONBOARDING_STARTED = "onboarding_started"
PROFILE_COMPLETED = "profile_completed"
ACTIVATION_COMPLETED = "activation_completed"
SESSION_STARTED = "session_started"
FEATURE_USED = "feature_used"
PURCHASE = "purchase"

ACTIVE_EVENT_TYPES = frozenset(
    {
        ACTIVATION_COMPLETED,
        SESSION_STARTED,
        FEATURE_USED,
        PURCHASE,
    }
)

USAGE_EVENT_TYPES = frozenset({SESSION_STARTED, FEATURE_USED})

LIFECYCLE_MILESTONE_EVENTS = (
    ONBOARDING_STARTED,
    PROFILE_COMPLETED,
    ACTIVATION_COMPLETED,
    PURCHASE,
)

FUNNEL_STEPS = (
    (SIGNED_UP, None),
    ("onboarding_started", "started_onboarding"),
    ("profile_completed", "completed_profile"),
    ("activated", "activated"),
    ("retained_week_1", "retained_week_1"),
    ("became_paid", "became_paid"),
)

EXPERIMENT_METRICS = (
    ("activation", "activated"),
    ("week_1_retention", "retained_week_1"),
    ("week_4_retention", "retained_week_4"),
    ("paid_conversion", "became_paid"),
)

FEATURE_NAMES = (
    "dashboard",
    "template_library",
    "automation_builder",
    "collaboration",
    "report_export",
)
