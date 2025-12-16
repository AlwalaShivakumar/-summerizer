from __future__ import annotations

import sys

from celery.__main__ import main


if __name__ == "__main__":
    # Use solo pool for async compatibility
    sys.argv = [
        "celery",
        "-A",
        "app.workers.celery_app",
        "worker",
        "--loglevel=INFO",
        "--pool=solo",
    ]
    main()
