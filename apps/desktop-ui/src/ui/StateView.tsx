import type { ReactNode } from "react";

export type StateViewState = "loading" | "empty" | "error";

export interface StateViewProps {
  state: StateViewState;
  title?: string;
  description?: ReactNode;
  /** Optional recovery control (retry, clear filter, open settings). */
  action?: ReactNode;
  /**
   * Override the announcement role. Defaults are loading/empty -> "status",
   * error -> "alert"; callers pass it explicitly when a screen's existing
   * contract pins the role.
   */
  role?: "status" | "alert";
  className?: string;
}

const DEFAULT_ROLE: Record<StateViewState, "status" | "alert"> = {
  loading: "status",
  empty: "status",
  error: "alert",
};

/**
 * F-070 primitive: the one shell for loading / empty / error. It carries the
 * live-region role, so a pane never renders a bare paragraph whose arrival is
 * silent to a screen reader.
 */
export function StateView({ state, title, description, action, role, className }: StateViewProps) {
  const classes = ["ui-state", `ui-state--${state}`, className ?? ""].filter(Boolean).join(" ");

  return (
    <div
      className={classes}
      role={role ?? DEFAULT_ROLE[state]}
      aria-live={state === "empty" || state === "loading" ? "polite" : undefined}
      aria-busy={state === "loading" ? true : undefined}
    >
      {state === "loading" ? <span className="ui-state__spinner" aria-hidden="true" /> : null}
      {title ? <p className="ui-state__title">{title}</p> : null}
      {description ? <p className="ui-state__body">{description}</p> : null}
      {action ? <div className="ui-state__action">{action}</div> : null}
    </div>
  );
}
