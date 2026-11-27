"""
genie.py
========
Local helper: find the Genie space created by the setup job (src/notebooks/02_setup_genie.py)
by its title. The app uses the same title convention at runtime.
"""
from __future__ import annotations

from .persona import COMPANY_NAME

TITLE = f"{COMPANY_NAME} — IT Procurement"


def find_space(w, title: str = TITLE) -> str | None:
    token = None
    while True:
        resp = w.genie.list_spaces(page_token=token) if token else w.genie.list_spaces()
        for s in (resp.spaces or []):
            if getattr(s, "title", None) == title:
                return s.space_id
        token = getattr(resp, "next_page_token", None)
        if not token:
            return None
