
"""Brand-level settings for the NDR Rescue system."""

DEFAULT_BRAND_CONFIG = {
    "brand_name": "Dellivery",
    "tone": "friendly",
    "supported_languages": ["en", "hi", "hinglish", "ta"],
    "allowed_actions": [
        "reattempt",
        "address_update",
        "prepaid",
        "rto",
    ],
}

EXECUTABLE_ACTIONS = {
    "reattempt",
    "address_update",
    "prepaid",
    "rto",
}

SUPPORTED_TONES = {
    "friendly",
    "professional",
    "concise",
}

SUPPORTED_LANGUAGES = {
    "en",
    "hi",
    "hinglish",
    "ta",
}


def get_brand_config(overrides=None):
    """Return a validated brand configuration."""
    config = DEFAULT_BRAND_CONFIG.copy()

    if overrides:
        config.update(overrides)

    if config["tone"] not in SUPPORTED_TONES:
        raise ValueError("Unsupported brand tone")

    if not set(config["supported_languages"]).issubset(
        SUPPORTED_LANGUAGES
    ):
        raise ValueError("Unsupported brand language")

    if not set(config["allowed_actions"]).issubset(
        EXECUTABLE_ACTIONS
    ):
        raise ValueError("Unsupported brand action")

    return config
