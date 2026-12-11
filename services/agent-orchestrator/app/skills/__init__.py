"""Skill packages (M-019): install transaction, inventory/versioning, selection.

* ``app.skills.loader``    — stream one dir/zip into a staging tree under the caps
* ``app.skills.install``   — the install transaction (stage, verify, swap, audit)
* ``app.skills.manage``    — the read model, preview/apply upgrade, pin, uninstall
* ``app.skills.selection`` — ``RunContext``/``SelectionOutcome``/traces

The package is a leaf: it reads the shipped F-049 loader and manifest edge and
never imports the API layer, so the seam can be driven from a test or an agent.
"""
