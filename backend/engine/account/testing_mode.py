"""Owner testing mode (env REVIEW_UNLOCK_ALL=true): no daily limits, no free-trial cut-offs, every course day open.

For the owner while building and reviewing. Never switch it on in a deployment that has paying learners.
`scripts/dev.ps1` turns it on for local development.
"""

import os


def unlimited() -> bool:
    return os.environ.get("REVIEW_UNLOCK_ALL", "").strip().lower() in ("1", "true", "yes")
