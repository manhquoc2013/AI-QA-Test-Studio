"""Typed settings (M-015 / F-054..F-056).

Four seams, each importable on its own so the load order stays trivial:

- ``app.settings.registry`` — the one place a key is declared (no connection).
- ``app.settings.resolve`` — the global -> workspace -> project ladder; it reads
  ``registry`` only and opens no connection of its own.
- ``app.settings.store`` — the single audited write path.
- ``app.api.settings_router`` — the seven HTTP routes.

Nothing here resolves a secret: a value is stored and returned as a ref.
"""
