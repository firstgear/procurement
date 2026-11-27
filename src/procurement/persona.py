"""
persona.py
==========
Single place to re-skin the demo. Everything customer-facing (generator, forecast labels,
UC comments, Genie instructions, dashboard titles) reads from here, and the app reads the
same value from the COMPANY_NAME env var (set in databricks.yml).

The default persona is a *fictional* Benelux universal bank. Any resemblance to a real
institution is unintended.
"""
import os

COMPANY_NAME = os.environ.get("COMPANY_NAME", "Scaldis Bank Group")
TOTAL_LABEL = f"{COMPANY_NAME} (total)"   # series label of the group-total forecast
