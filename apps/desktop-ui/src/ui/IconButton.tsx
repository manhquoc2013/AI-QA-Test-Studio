import { forwardRef } from "react";
import type { ButtonHTMLAttributes } from "react";

export type IconButtonSize = "md" | "sm";

export interface IconButtonProps extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, "aria-label"> {
  /** Required: an icon-only control has no accessible name of its own. */
  "aria-label": string;
  size?: IconButtonSize;
  ghost?: boolean;
}

/**
 * F-070 primitive: square icon control, 32x32 (28x28 for `size="sm"`), so it
 * shares the baseline of a 32px Button/TextInput in the same row.
 */
export const IconButton = forwardRef<HTMLButtonElement, IconButtonProps>(function IconButton(
  { size = "md", ghost = false, className, type = "button", ...rest },
  ref,
) {
  const classes = [
    "ui-icon-btn",
    size === "sm" ? "ui-icon-btn--sm" : "",
    ghost ? "ui-icon-btn--ghost" : "",
    className ?? "",
  ]
    .filter(Boolean)
    .join(" ");

  return <button {...rest} ref={ref} type={type} className={classes} />;
});
