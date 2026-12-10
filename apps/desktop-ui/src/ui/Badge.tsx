import type { ReactNode } from "react";

export type BadgeTone = "neutral" | "accent" | "info" | "success" | "warning" | "danger";

export interface BadgeProps {
  tone?: BadgeTone;
  size?: "md" | "sm";
  /** Leading dot, for status lists where the pill carries no icon. */
  dot?: boolean;
  title?: string;
  children: ReactNode;
  className?: string;
}

/**
 * F-070 primitive: a status pill. Colour comes from the role map only —
 * `tone` selects which `--theme-*` pair is applied in `ui.css`, never a
 * literal. The pill never shrinks, so a long title beside it truncates first.
 */
export function Badge({ tone = "neutral", size = "md", dot = false, title, children, className }: BadgeProps) {
  const classes = [
    "ui-badge",
    `ui-badge--${tone}`,
    size === "sm" ? "ui-badge--sm" : "",
    className ?? "",
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <span className={classes} title={title}>
      {dot ? <span className="ui-badge__dot" aria-hidden="true" /> : null}
      <span className="ui-badge__label">{children}</span>
    </span>
  );
}
