import type { ReactNode } from "react";

export interface FieldProps {
  /** Visible label text; the primitive wires the <label for> itself. */
  label: string;
  /** id of the control this label belongs to. */
  htmlFor: string;
  hint?: string;
  /** When set it wins over `hint` and is announced as an alert. */
  error?: string;
  children: ReactNode;
  className?: string;
}

/**
 * F-070 primitive: label + control + hint/error, as one vertical unit.
 * Errors are rendered with role="alert" so a failed save is announced without
 * moving focus (behaviour preserved from the settings dialog).
 */
export function Field({ label, htmlFor, hint, error, children, className }: FieldProps) {
  const classes = ["ui-field", className ?? ""].filter(Boolean).join(" ");
  const hintId = hint && !error ? `${htmlFor}-hint` : undefined;
  const errorId = error ? `${htmlFor}-error` : undefined;

  return (
    <div className={classes}>
      <label className="ui-field__label" htmlFor={htmlFor}>
        {label}
      </label>
      {children}
      {error ? (
        <p className="ui-field__error" id={errorId} role="alert">
          {error}
        </p>
      ) : hint ? (
        <p className="ui-field__hint" id={hintId}>
          {hint}
        </p>
      ) : null}
    </div>
  );
}
