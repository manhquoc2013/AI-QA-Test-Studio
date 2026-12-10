import { forwardRef } from "react";
import type { InputHTMLAttributes } from "react";

export type TextInputSize = "md" | "sm";

export interface TextInputProps extends Omit<InputHTMLAttributes<HTMLInputElement>, "size"> {
  inputSize?: TextInputSize;
  /** Machine values (paths, ids, diffs) get the mono face. */
  mono?: boolean;
  /** Grow to fill the remaining row width; keeps min-width: 0 for truncation. */
  fill?: boolean;
}

/**
 * F-070 primitive. 32px (28px for `inputSize="sm"`), radius --theme-radius-sm,
 * 1px border. Invalid state is driven by `aria-invalid`, which is also the
 * accessibility-correct signal — the border follows it in `ui.css`.
 */
export const TextInput = forwardRef<HTMLInputElement, TextInputProps>(function TextInput(
  { inputSize = "md", mono = false, fill = false, className, type = "text", ...rest },
  ref,
) {
  const classes = [
    "ui-input",
    inputSize === "sm" ? "ui-input--sm" : "",
    mono ? "ui-input--mono" : "",
    fill ? "ui-input--fill" : "",
    className ?? "",
  ]
    .filter(Boolean)
    .join(" ");

  return <input {...rest} ref={ref} type={type} className={classes} />;
});
