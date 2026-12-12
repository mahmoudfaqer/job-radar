"""The job boards the radar knows how to read.

Order matters only for how the digest prints. Each module is independent: if
one board changes its markup or starts refusing us, the others still run.
"""

from . import indeed, linkedin, tanqeeb, wuzzuf

SOURCES = [wuzzuf, linkedin, tanqeeb, indeed]

BY_NAME = {module.NAME: module for module in SOURCES}
