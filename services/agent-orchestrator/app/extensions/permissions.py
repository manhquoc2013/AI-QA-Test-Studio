"""Project-scoped filesystem and network gate for plugins (C3 / ADR-010).

A plugin gets exactly what its manifest declared and nothing else. The gate is
the only place that decides, so a hook cannot widen its own scope:

* **filesystem** — an entry is a *project-relative prefix matched component by
  component* (``tests`` allows ``tests/x.py`` but not ``tests-evil/x.py`` nor
  ``tests/../src/x.py``). The resolved real path must still sit under the scope
  root; a symlink that points outside it is refused, and the file is opened on
  the path that was resolved and re-checked (no follow-the-link-after-consent).
* **network** — the host is canonicalised as a single LDH label chain before any
  socket exists: no userinfo, no port smuggling, no IPv6 literal, no CR/LF; the
  port must be 1..65535. A wildcard entry ``*.example.com`` never matches the
  apex.
* **audit** — a refusal writes one ``deny`` row and then raises; a denial is
  never silent and never retried into a second row.
"""
from __future__ import annotations

import os
import re
import stat
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, NoReturn, Optional, Sequence

#: One DNS label chain: LDH labels, no wildcard, no userinfo, no brackets.
_HOST_RE = re.compile(
    r"^(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*$"
)
MAX_HOST_CHARS = 253
#: A host-only entry covers the TLS default; other ports must be spelled out.
DEFAULT_PORTS = frozenset({443})

_OPEN_FLAGS = {
    "read": os.O_RDONLY,
    "write": os.O_WRONLY | os.O_CREAT,
}


def _is_link(info: os.stat_result) -> bool:
    """True for a symlink or a win32 reparse point (junction / mount point).

    ``os.path.realpath`` resolves both on Windows, but a link planted between the
    resolve and the open is only visible with ``os.lstat`` + the reparse bit (S-3);
    ``stat.S_ISLNK`` alone misses a junction.
    """
    if stat.S_ISLNK(info.st_mode):
        return True
    attributes = getattr(info, "st_file_attributes", 0)
    return bool(attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))


@dataclass(frozen=True)
class ScopeSpec:
    """The manifest-declared scopes, already validated by ``manifest.py``."""

    fs_read: Sequence[str] = ()
    fs_write: Sequence[str] = ()
    hosts: Sequence[str] = ()
    #: Kept for callers that carry the envelope's ``PluginPermissions`` verbatim.
    source: Any = field(default=None, compare=False, repr=False)

    @classmethod
    def from_permissions(cls, permissions: Any) -> "ScopeSpec":
        return cls(
            fs_read=tuple(getattr(permissions, "read_paths", ()) or ()),
            fs_write=tuple(getattr(permissions, "write_paths", ()) or ()),
            hosts=tuple(getattr(permissions, "allowed_hosts", ()) or ()),
            source=permissions,
        )


class PermissionDenied(Exception):
    """The action left the declared scope; the plugin must not perform it."""

    def __init__(
        self, plugin_id: str, kind: str, target: str, reason: str = "out_of_scope"
    ) -> None:
        self.plugin_id = plugin_id
        self.kind = kind
        self.target = target
        self.reason = reason
        super().__init__(f"{plugin_id} {kind} denied {target!r}: {reason}")


class OpenedFile:
    """An already-authorised handle. The caller closes it (or lets it go)."""

    def __init__(self, fd: int, path: str) -> None:
        self._fd: Optional[int] = fd
        self.path = path

    def fileno(self) -> int:
        if self._fd is None:
            raise ValueError("handle is closed")
        return self._fd

    def close(self) -> None:
        if self._fd is not None:
            os.close(self._fd)
            self._fd = None

    def __enter__(self) -> "OpenedFile":
        return self

    def __exit__(self, *_exc: Any) -> None:
        self.close()

    def __del__(self) -> None:  # pragma: no cover - interpreter teardown
        try:
            self.close()
        except OSError:
            pass


def _entry_parts(entry: str) -> tuple[str, ...]:
    normalized = entry.replace("\\", "/")
    return tuple(
        os.path.normcase(part) for part in normalized.split("/") if part and part != "."
    )


class PermissionGuard:
    """Mediates one plugin's filesystem and network access inside one project."""

    def __init__(
        self,
        scope_root: os.PathLike[str] | str,
        spec: ScopeSpec,
        *,
        audit: Any = None,
        plugin_id: str = "extension",
        kind: str = "rule",
        level: str = "project",
    ) -> None:
        self._root = os.path.realpath(str(scope_root))
        self._spec = spec
        self._audit = audit
        self._plugin_id = plugin_id
        self._kind = kind
        self._level = level
        self._read_entries = tuple(_entry_parts(entry) for entry in spec.fs_read)
        self._write_entries = tuple(_entry_parts(entry) for entry in spec.fs_write)

    # -- filesystem -------------------------------------------------------

    def check_fs(
        self, mode: str, rel: str, *, plugin_id: Optional[str] = None
    ) -> OpenedFile:
        """Resolve, authorise, then open — or raise ``PermissionDenied``."""
        if mode not in _OPEN_FLAGS:
            raise ValueError(f"mode must be read or write, got {mode!r}")
        entries = self._read_entries if mode == "read" else self._write_entries
        target = Path(rel)
        if target.is_absolute():
            self._deny(plugin_id, mode, str(rel), "absolute_path")
        resolved = self._resolve(target)
        parts = self._relative_parts(resolved)
        if parts is None:
            self._deny(plugin_id, mode, str(rel), "escapes_project_root")
        if not any(parts[: len(entry)] == entry for entry in entries if entry):
            self._deny(plugin_id, mode, str(rel), "outside_declared_scope")
        # A link anywhere on the authorised chain is a pointer out of the project,
        # even when ``realpath`` was already taken: refuse it before any ``os.open``.
        if self._linked_parent(os.path.join(self._root, str(target))) is not None:
            self._deny(plugin_id, mode, str(rel), "linked_path")
        return self._open(plugin_id, mode, str(rel), resolved)

    def _resolve(self, target: Path) -> str:
        """Real path of ``target``; a missing leaf resolves against its parent."""
        candidate = os.path.join(self._root, str(target))
        try:
            return os.path.realpath(candidate, strict=True)
        except OSError:
            parent = os.path.dirname(candidate)
            leaf = os.path.basename(candidate)
            base = os.path.realpath(parent, strict=False)
            return os.path.join(base, leaf)

    def _relative_parts(self, resolved: str) -> Optional[tuple[str, ...]]:
        rel = os.path.relpath(
            os.path.normcase(resolved), os.path.normcase(self._root)
        )
        if rel == os.pardir or rel.startswith(os.pardir + os.sep):
            return None
        if os.path.isabs(rel):
            return None
        return tuple(os.path.normcase(part) for part in rel.split(os.sep) if part)

    def _linked_parent(self, path: str) -> Optional[str]:
        """First ancestor of ``path`` below the scope root that is a link/reparse point.

        ``O_NOFOLLOW`` is 0 on win32 and only guards the leaf, so the directory
        chain is checked with ``os.lstat`` before the open: a junction at any level
        between the root and the leaf would otherwise be followed silently (S-3).
        Components above the root are already resolved by ``__init__``.
        """
        root = os.path.abspath(self._root)
        parent = os.path.dirname(os.path.abspath(path))
        rel = os.path.relpath(os.path.normcase(parent), os.path.normcase(root))
        if rel in (os.curdir, ""):
            return None
        if rel == os.pardir or rel.startswith(os.pardir + os.sep):
            return None  # outside the root: the scope check refuses this first
        current = root
        for part in rel.split(os.sep):
            current = os.path.join(current, part)
            try:
                info = os.lstat(current)
            except OSError:  # a missing parent: ``os.open`` reports it
                return None
            if _is_link(info):
                return current
        return None

    def _linked_leaf(self, path: str) -> bool:
        """True when the leaf itself is a link/reparse point (leaf-swap, S-3)."""
        try:
            info = os.lstat(path)
        except OSError:  # the leaf does not exist yet (write) or vanished
            return False
        return _is_link(info)

    @staticmethod
    def _parent_identity(path: str) -> Optional[tuple[int, int]]:
        """``(st_dev, st_ino)`` of ``path``'s parent, or ``None`` when unreadable."""
        try:
            info = os.stat(os.path.dirname(path))
        except OSError:  # pragma: no cover - vanished parent: open fails on its own
            return None
        return (info.st_dev, info.st_ino)

    def _open(
        self, plugin_id: Optional[str], mode: str, rel: str, resolved: str
    ) -> OpenedFile:
        if self._linked_parent(resolved) is not None or self._linked_leaf(resolved):
            self._deny(plugin_id, mode, rel, "linked_path")
        exists = os.path.exists(resolved)
        flags = _OPEN_FLAGS[mode] | getattr(os, "O_NOFOLLOW", 0)
        flags |= getattr(os, "O_BINARY", 0)
        before = os.stat(resolved) if exists else None
        # A leaf created by this call has no ``before`` identity, so the parent it
        # lands in must be the same directory before and after the create (S-3).
        parent_before = None if exists else self._parent_identity(resolved)
        try:
            fd = os.open(resolved, flags, 0o600)
        except OSError as exc:
            raise PermissionDenied(
                self._plugin_id if plugin_id is None else plugin_id,
                self._kind,
                rel,
                f"open_failed:{exc.errno}",
            ) from exc
        # A swap between the resolve above and this open would surface as a
        # different file identity; refuse rather than write through it.
        after = os.fstat(fd)
        if before is not None and (before.st_dev, before.st_ino) != (
            after.st_dev,
            after.st_ino,
        ):
            os.close(fd)
            self._deny(plugin_id, mode, rel, "replaced_after_check")
        if parent_before is not None and self._parent_identity(resolved) != parent_before:
            os.close(fd)
            self._deny(plugin_id, mode, rel, "parent_replaced")
        return OpenedFile(fd, resolved)

    # -- network ----------------------------------------------------------

    def check_net(self, host: str, port: int, *, plugin_id: Optional[str] = None) -> None:
        """Allow only a declared host/port pair; never opens a socket itself."""
        canonical = self._canonical_host(host)
        port_number = self._canonical_port(port)
        if canonical is None:
            self._deny(plugin_id, "net", f"{host!r}:{port!r}", "invalid_host")
        if port_number is None:
            self._deny(plugin_id, "net", f"{host!r}:{port!r}", "invalid_port")
        for entry in self._spec.hosts:
            if self._host_entry_matches(str(entry), canonical, port_number):
                return
        self._deny(plugin_id, "net", f"{canonical}:{port_number}", "host_not_declared")

    def _canonical_host(self, host: Any) -> Optional[str]:
        if not isinstance(host, str) or not host or len(host) > MAX_HOST_CHARS:
            return None
        if not host.isascii():
            return None
        # Control characters are refused before the regex so a CRLF cannot splice
        # a header even if a future edit loosens the pattern (T-04).
        if any(ord(char) < 0x21 or ord(char) == 0x7F for char in host):
            return None
        if not _HOST_RE.match(host):
            return None
        return host.lower()

    def _canonical_port(self, port: Any) -> Optional[int]:
        if isinstance(port, bool) or not isinstance(port, int):
            return None
        if not 1 <= port <= 65535:
            return None
        return port

    def _host_entry_matches(self, entry: str, host: str, port: int) -> bool:
        host_entry, _, port_entry = entry.rpartition(":")
        if not host_entry:  # no explicit port in the entry
            host_entry, ports = entry, DEFAULT_PORTS
        else:
            try:
                ports = frozenset({int(port_entry)})
            except ValueError:
                return False
        if port not in ports:
            return False
        entry_lower = host_entry.strip().lower()
        if entry_lower.startswith("*."):
            suffix = entry_lower[2:]
            return host.endswith("." + suffix) and host.count(".") == suffix.count(".") + 1
        return host == entry_lower

    # -- internals --------------------------------------------------------

    def _deny(
        self, plugin_id: Optional[str], mode: str, target: str, reason: str
    ) -> NoReturn:
        actor_id = self._plugin_id if plugin_id is None else plugin_id
        if self._audit is not None:
            decision = f"fs:{mode}" if mode in _OPEN_FLAGS else "net"
            self._audit.append(
                "deny",
                self._level,
                self._kind,
                actor_id,
                target,
                decision,
                detail={"reason_code": reason},
            )
        raise PermissionDenied(actor_id, self._kind, target, reason)
