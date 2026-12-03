"""Smart File Organizer: sorts files into category folders by extension."""

import logging

__version__ = "1.0.0"

# Library best practice: the package's logger always has at least one handler,
# so using the modules without the CLI never prints stray log lines.
logging.getLogger("smart_organizer").addHandler(logging.NullHandler())
