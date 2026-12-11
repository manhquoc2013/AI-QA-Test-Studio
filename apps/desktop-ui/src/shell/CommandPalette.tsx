import { useEffect, useMemo, useRef, useState } from "react";
import { Dialog, StateView, TextInput } from "../ui";

export interface PaletteCommand {
  id: string;
  label: string;
  /** Short right-aligned hint: the section it opens, or its shortcut. */
  hint?: string;
  run: () => void;
}

/**
 * F-071 command palette (ADR-014 §4), opened with Ctrl/Cmd+K.
 *
 * Arrow keys move the active row, Enter runs it, Escape closes — the Dialog
 * primitive owns Escape and the focus trap, the input owns the arrow keys.
 * Filtering is a case-insensitive substring over label + hint; it is
 * deliberately diacritic-sensitive because the command labels are Vietnamese
 * and a person types what they see.
 */
export function CommandPalette({
  open,
  onClose,
  commands,
}: {
  open: boolean;
  onClose: () => void;
  commands: ReadonlyArray<PaletteCommand>;
}) {
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!open) return undefined;
    setQuery("");
    setActive(0);
    const handle = window.setTimeout(() => inputRef.current?.focus(), 0);
    return () => window.clearTimeout(handle);
  }, [open]);

  const matches = useMemo(() => {
    const needle = query.trim().toLowerCase();
    if (!needle) return commands;
    return commands.filter((command) =>
      `${command.label} ${command.hint ?? ""}`.toLowerCase().includes(needle),
    );
  }, [commands, query]);

  useEffect(() => {
    if (active > matches.length - 1) setActive(0);
  }, [active, matches]);

  const runAt = (index: number) => {
    const command = matches[index];
    if (!command) return;
    onClose();
    command.run();
  };

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title="Lệnh nhanh"
      description="Ctrl/Cmd+K để mở. Dùng ↑↓ để chọn, Enter để chạy, Esc để đóng."
      width="sm"
    >
      <div className="palette">
        <TextInput
          ref={inputRef}
          value={query}
          placeholder="Gõ để lọc lệnh…"
          aria-label="Lọc lệnh"
          aria-controls="palette-list"
          aria-activedescendant={matches[active] ? `palette-${matches[active].id}` : undefined}
          onChange={(event) => {
            setQuery(event.target.value);
            setActive(0);
          }}
          onKeyDown={(event) => {
            if (event.key === "ArrowDown") {
              event.preventDefault();
              setActive((index) => Math.min(index + 1, matches.length - 1));
            } else if (event.key === "ArrowUp") {
              event.preventDefault();
              setActive((index) => Math.max(index - 1, 0));
            } else if (event.key === "Enter") {
              event.preventDefault();
              runAt(active);
            }
          }}
        />
        {matches.length === 0 ? (
          // The empty state lives outside `role="listbox"`: a listbox may only
          // own options, so a status paragraph inside it is invalid ARIA.
          <StateView
            state="empty"
            title="Không có lệnh khớp"
            description={`Không có lệnh khớp “${query}”. Thử từ khoá khác, hoặc Esc để đóng.`}
          />
        ) : (
          <div className="palette__list" id="palette-list" role="listbox" aria-label="Lệnh">
            {matches.map((command, index) => (
              <button
                key={command.id}
                type="button"
                role="option"
                id={`palette-${command.id}`}
                aria-selected={index === active}
                className="palette__item"
                data-active={index === active ? "true" : undefined}
                onMouseEnter={() => setActive(index)}
                onClick={() => runAt(index)}
              >
                <span className="palette__label">{command.label}</span>
                {command.hint ? <span className="palette__hint">{command.hint}</span> : null}
              </button>
            ))}
          </div>
        )}
      </div>
    </Dialog>
  );
}
