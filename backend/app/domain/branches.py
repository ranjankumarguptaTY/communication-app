"""Branches students pick when they register (CSE, Mechanical, ...).

The list is data (`branches` collection), kept by the super admin and platform
staff with the `branches` permission. A student whose branch is not listed picks
"Other" and types it; that text is kept as their branch.
"""

import re
from typing import Annotated

from pydantic import StringConstraints

MAX_LENGTH = 60
# Letters, digits, spaces and the punctuation branch names use ("AI & ML", "Electrical (EEE)").
NAME_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9 &().,'/+-]*$"
_NAME_RE = re.compile(NAME_PATTERN)
_SPACES = re.compile(r"\s+")
OTHER = "other"  # always offered by the form; never a stored list entry

BranchName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_LENGTH, pattern=NAME_PATTERN)
]

# Seeded once, when the collection is empty; the super admin edits them afterwards.
DEFAULT_BRANCHES: tuple[str, ...] = (
    "CSE", "IT", "ECE", "EEE", "Mechanical", "Civil", "Chemical",
    "AI & ML", "Data Science", "Biotechnology", "MCA", "MBA",
)


def clean(name: str) -> str:
    """One space between words, none at the ends."""
    return _SPACES.sub(" ", name).strip()


def is_valid(name: str) -> bool:
    return 0 < len(name) <= MAX_LENGTH and bool(_NAME_RE.match(name))


def key(name: str) -> str:
    """Case-insensitive identity: "cse", "CSE" and " Cse " are one branch."""
    return clean(name).lower()
