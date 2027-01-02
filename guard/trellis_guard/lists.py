"""The two lists only the maintainer can write: private names, and terms allowed in one repository."""

import contextlib
import fcntl
import os

from .system import HOME

NAMES = HOME / "private-names"
ALLOWED = HOME / "allowed-terms"
NAMES_VARIABLE = "TRELLIS_PRIVATE_NAMES"
ALLOWED_VARIABLE = "TRELLIS_ALLOWED_TERMS"


def lines(path):
    try:
        return [line.strip() for line in path.read_text().splitlines() if line.strip()]
    except FileNotFoundError:
        return []


def from_variable(name):
    return [entry.strip() for entry in os.environ.get(name, "").split(";") if entry.strip()]


def private_names():
    return list(dict.fromkeys(lines(NAMES) + from_variable(NAMES_VARIABLE)))


def allowed_terms(repository):
    """The exact texts allowed in this repository."""
    if not repository:
        return set()
    entries = lines(ALLOWED) + from_variable(ALLOWED_VARIABLE)
    found = set()
    for entry in entries:
        where, colon, term = entry.partition(":")
        if colon and where.strip().lower() == repository.lower():
            found.add(term.strip())
    return found


def write(path, entries):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    path.write_text("".join(f"{entry}\n" for entry in entries))
    path.chmod(0o600)


@contextlib.contextmanager
def alone():
    """So that two changes made at once do not undo each other."""
    HOME.mkdir(mode=0o700, parents=True, exist_ok=True)
    with open(HOME / "lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def add(path, entry):
    with alone():
        entries = lines(path)
        if entry not in entries:
            write(path, entries + [entry])


def remove(path, entry):
    """True if the entry was there."""
    with alone():
        entries = lines(path)
        kept = [each for each in entries if each.lower() != entry.lower()]
        if kept != entries:
            write(path, kept)
        return kept != entries
