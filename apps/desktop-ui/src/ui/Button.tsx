import { forwardRef } from "react";
import type { ButtonHTMLAttributes } from "react";

export type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";
export type ButtonSize = "md" | "sm";

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  /** Stretch to the container width (dialog footers, sidebars). */
  block?: boolean;
}

/**
 * F-070 primitive. One-line control: 32px tall (28px for `size="sm"`),
 * radius --theme-radius-sm, 1px border, focus-visible from tokens.css, disabled
 * opacity .55. Visual state lives in `ui.css`; this file carries no colour.
 *
 * `type` defaults to "button" so a Button inside a form never submits by
 * accident — pass `type="submit"` explicitly where submission is intended.
 */
export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { variant = "secondary", size = "md", block = false, className, type = "button", ...rest },
  ref,
) {
  const classes = [
    "ui-btn",
    `ui-btn--${variant}`,
    size === "sm" ? "ui-btn--sm" : "",
    block ? "ui-btn--block" : "",
    className ?? "",
  ]
    .filter(Boolean)
    .join(" ");

  return <button {...rest} ref={ref} type={type} className={classes} />;
});
