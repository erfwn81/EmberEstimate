"""EmberEstimate web app: a local-only FastAPI backend for the React front end in ``web/``.

It reads the git-ignored Phase 4 outputs (``data/active_fire``) and reports
(``reports/active_fire``). It serves only the loopback interface, because the data contain
DINS-derived outcomes whose reuse terms are unconfirmed.
"""
