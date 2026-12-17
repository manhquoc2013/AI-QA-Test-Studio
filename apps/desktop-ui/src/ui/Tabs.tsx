import { useRef, type KeyboardEvent, type ReactNode } from "react";

export interface TabItem {
  id: string;
  label: ReactNode;
  disabled?: boolean;
}

export interface TabsProps {
  items: ReadonlyArray<TabItem>;
  value: string;
  onChange: (id: string) => void;
  /** Accessible name of the tablist ("Workspace", "Settings sections", ...). */
  label: string;
  /** Prefix for the generated tab/panel ids, so multiple tablists can coexist. */
  idPrefix?: string;
  className?: string;
}

/**
 * F-070 primitive: controlled tablist. It renders the tabs only — the panel
 * keeps its own `role="tabpanel"` and `aria-labelledby`, because the panel
 * content belongs to the caller.
 */
export function Tabs({ items, value, onChange, label, idPrefix = "ui-tab", className }: TabsProps) {
  const classes = ["ui-tabs", className ?? ""].filter(Boolean).join(" ");
  const tabRefs = useRef(new Map<string, HTMLButtonElement>());
  const enabledItems = items.filter((item) => !item.disabled);
  // Roving tabIndex: the selected tab is the single Tab stop; when the
  // controlled value names no enabled tab, fall back to the first enabled one.
  const activeId = enabledItems.some((item) => item.id === value)
    ? value
    : enabledItems[0]?.id;

  const handleKeyDown = (event: KeyboardEvent<HTMLButtonElement>, id: string) => {
    if (!["ArrowRight", "ArrowLeft", "Home", "End"].includes(event.key)) return;
    if (enabledItems.length === 0) return;
    event.preventDefault();
    let current = enabledItems.findIndex((item) => item.id === id);
    if (current < 0) current = enabledItems.findIndex((item) => item.id === value);
    if (current < 0) current = 0;
    let nextIndex = current;
    switch (event.key) {
      case "ArrowRight":
        nextIndex = (current + 1) % enabledItems.length;
        break;
      case "ArrowLeft":
        nextIndex = (current - 1 + enabledItems.length) % enabledItems.length;
        break;
      case "Home":
        nextIndex = 0;
        break;
      case "End":
        nextIndex = enabledItems.length - 1;
        break;
    }
    const next = enabledItems[nextIndex];
    if (!next) return;
    onChange(next.id);
    tabRefs.current.get(next.id)?.focus();
  };

  return (
    <div role="tablist" aria-label={label} className={classes}>
      {items.map((item) => (
        <button
          key={item.id}
          ref={(node) => {
            if (node) tabRefs.current.set(item.id, node);
            else tabRefs.current.delete(item.id);
          }}
          type="button"
          role="tab"
          id={`${idPrefix}-${item.id}`}
          aria-selected={value === item.id}
          aria-controls={`${idPrefix}-panel-${item.id}`}
          tabIndex={item.id === activeId ? 0 : -1}
          disabled={item.disabled}
          className="ui-tab"
          onClick={() => onChange(item.id)}
          onKeyDown={(event) => handleKeyDown(event, item.id)}
        >
          {item.label}
        </button>
      ))}
    </div>
  );
}
