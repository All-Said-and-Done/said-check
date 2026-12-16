"""said-check: an open-source caption quality checker."""

from .cues import Cue, Word, load, parse_text
from .rules import Issue, Profile, Severity, check

__version__ = "0.2.0"
__all__ = ["Cue", "Word", "Issue", "Profile", "Severity", "check", "load", "parse_text"]
