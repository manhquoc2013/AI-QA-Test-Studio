import type { ReactNode, TableHTMLAttributes } from "react";

export interface TableProps extends TableHTMLAttributes<HTMLTableElement> {
  caption?: ReactNode;
  children: ReactNode;
}

/**
 * F-070 primitive: presentational wrapper over a real <table> so the header,
 * row rules and cell insets come from tokens. Cells that hold a long path take
 * `className="ui-table__truncate"` (min-width: 0 + ellipsis); the caller stays
 * responsible for the column semantics.
 */
export function Table({ caption, className, children, ...rest }: TableProps) {
  return (
    <table {...rest} className={["ui-table", className ?? ""].filter(Boolean).join(" ")}>
      {caption ? <caption>{caption}</caption> : null}
      {children}
    </table>
  );
}
