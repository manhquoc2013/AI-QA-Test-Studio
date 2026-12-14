"""Secret stores for the two ref schemes (F-044 / AC-23).

``env`` reads the process environment; ``keyring`` is an injected store so tests
and the API layer can supply the platform keyring without this module importing
it. Rotation is a store-side swap: no database write changes a ref.
"""
from __future__ import annotations

import os
from typing import Any, Mapping


class InMemorySecretStore:
    """Test/double store: a plain mapping behind the ``get`` seam."""

    def __init__(self, secrets: Mapping[str, str] | None = None) -> None:
        self._secrets: dict[str, str] = dict(secrets or {})

    def get(self, key: str) -> str | None:
        return self._secrets.get(str(key))

    def put(self, key: str, value: str) -> None:
        self._secrets[str(key)] = str(value)

    def revoke(self, key: str) -> None:
        self._secrets.pop(str(key), None)


class EnvSecretStore:
    """``env://NAME`` — the value never leaves this process."""

    def __init__(self, environ: Mapping[str, str] | None = None) -> None:
        self._environ = environ if environ is not None else os.environ

    def get(self, key: str) -> str | None:
        return self._environ.get(str(key))


class KeyringSecretStore:
    """``keyring://service/key`` through the optional ``keyring`` package."""

    def __init__(self) -> None:
        self._keyring: Any = None

    def _backend(self) -> Any:
        if self._keyring is None:
            import keyring  # type: ignore[import-not-found]  # optional dependency

            self._keyring = keyring
        return self._keyring

    def get(self, key: str) -> str | None:
        service, _, name = str(key).partition("/")
        return self._backend().get_password(service, name or service)

    def put(self, key: str, value: str) -> None:
        """Write the value to the OS credential store (DPAPI/Keychain/libsecret).

        The value never lands in the settings database: the record keeps only
        ``keyring://<service>/<name>``. Encryption at rest is the backend's job —
        on Windows that is DPAPI, bound to the user account.
        """
        service, _, name = str(key).partition("/")
        self._backend().set_password(service, name or service, str(value))

    def revoke(self, key: str) -> None:
        """Remove a stored value; a missing entry is not an error."""
        service, _, name = str(key).partition("/")
        try:
            self._backend().delete_password(service, name or service)
        except Exception:  # the backend raises when nothing is stored
            return


def default_store() -> Any:
    """The keyring-backed store used when the caller injects none."""
    return KeyringSecretStore()
