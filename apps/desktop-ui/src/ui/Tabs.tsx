import type { ReactNode } from "react";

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

  return (
    <div role="tablist" aria-label={label} className={classes}>
      {items.map((item) => (
        <button
          key={item.id}
          type="button"
          role="tab"
          id={`${idPrefix}-${item.id}`}
          aria-selected={value === item.id}
          aria-controls={`${idPrefix}-panel-${item.id}`}
          disabled={item.disabled}
          className="ui-tab"
          onClick={() => onChange(item.id)}
        >
          {item.label}
        </button>
      ))}
    </div>
  );
}
