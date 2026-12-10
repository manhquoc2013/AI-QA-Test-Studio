import type { ReactNode } from "react";

export interface CardProps {
  title?: ReactNode;
  /** Right-hand slot of the head row (actions stay flex-shrink: 0). */
  actions?: ReactNode;
  /** Padding of the body; `flush` for a table or list that owns its own insets. */
  bodyPadding?: "default" | "flush";
  children?: ReactNode;
  className?: string;
}

/**
 * F-070 primitive: the panel surface (1px --theme-line-1, --theme-radius-md)
 * used for every grouped block. The title truncates; the actions column never
 * does.
 */
export function Card({ title, actions, bodyPadding = "default", children, className }: CardProps) {
  const classes = ["ui-card", className ?? ""].filter(Boolean).join(" ");
  const hasHead = title !== undefined || actions !== undefined;

  return (
    <section className={classes}>
      {hasHead ? (
        <header className="ui-card__head">
          {title === undefined ? null : <h2 className="ui-card__title">{title}</h2>}
          {actions ? <div className="ui-card__actions">{actions}</div> : null}
        </header>
      ) : null}
      <div
        className={
          bodyPadding === "flush" ? "ui-card__body ui-card__body--flush" : "ui-card__body"
        }
      >
        {children}
      </div>
    </section>
  );
}
