import { forwardRef } from "react";
import type { SelectHTMLAttributes } from "react";

export type SelectSize = "md" | "sm";

export interface SelectProps extends Omit<SelectHTMLAttributes<HTMLSelectElement>, "size"> {
  selectSize?: SelectSize;
  mono?: boolean;
}

/**
 * F-070 primitive. Native <select> so the OS picker and keyboard behaviour are
 * preserved; only the box is themed. 32px (28px for `selectSize="sm"`).
 */
export const Select = forwardRef<HTMLSelectElement, SelectProps>(function Select(
  { selectSize = "md", mono = false, className, ...rest },
  ref,
) {
  const classes = [
    "ui-select",
    selectSize === "sm" ? "ui-select--sm" : "",
    mono ? "ui-select--mono" : "",
    className ?? "",
  ]
    .filter(Boolean)
    .join(" ");

  return <select {...rest} ref={ref} className={classes} />;
});
