"""Vercel serverless entrypoint.

Vercel's Python runtime serves the module-level ASGI ``app`` exported here;
``vercel.json`` rewrites every route to this function. We add the backend root
(the parent of this ``api/`` directory) to ``sys.path`` so ``app.*`` imports
resolve regardless of the function's working directory.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.main import app  # noqa: E402  (import after sys.path tweak)

__all__ = ["app"]
