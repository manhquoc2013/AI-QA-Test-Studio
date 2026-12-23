"""TestSuite application package (M-032 / F-108, design DR-1).

``service`` owns the suite use-cases over :class:`app.repository.repository.Repository`;
``router`` is the only HTTP surface and is mounted once in ``app.api.server``
behind ``_require_settings_token``. No SQL lives here — every read/write goes
through the repository seam.
"""
