import { useEffect, useId, useRef } from "react";
import type { ReactNode } from "react";
import { Button } from "./Button";

export interface DialogProps {
  open: boolean;
  onClose: () => void;
  title: string;
  description?: ReactNode;
  children?: ReactNode;
  /** Footer slot (typically Buttons); omitted when the dialog is read-only. */
  footer?: ReactNode;
  width?: "sm" | "md" | "lg";
  closeLabel?: string;
}

/**
 * F-070 primitive: modal dialog. Escape closes, focus moves into the panel on
 * open and back to the trigger on unmount, and the backdrop is a real button
 * so a pointer user can dismiss without a keyboard. The overlay colour is
 * --theme-bg-overlay and the floating shadow is --theme-shadow-floating, in
 * both themes.
 */
export function Dialog({
  open,
  onClose,
  title,
  description,
  children,
  footer,
  width = "md",
  closeLabel = "Đóng",
}: DialogProps) {
  const panelRef = useRef<HTMLDivElement>(null);
  const titleId = useId();

  useEffect(() => {
    if (!open) return undefined;

    const previous = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    panelRef.current?.focus();

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      event.preventDefault();
      onClose();
    };

    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
      previous?.focus();
    };
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div className="ui-dialog-overlay">
      <button type="button" className="ui-dialog-backdrop" aria-label={closeLabel} onClick={onClose} />
      <div
        ref={panelRef}
        className={["ui-dialog", width === "md" ? "" : `ui-dialog--${width}`]
          .filter(Boolean)
          .join(" ")}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        tabIndex={-1}
      >
        <header className="ui-dialog__head">
          <h2 className="ui-dialog__title" id={titleId}>
            {title}
          </h2>
          <Button variant="ghost" size="sm" onClick={onClose}>
            {closeLabel}
          </Button>
        </header>
        {description ? <p className="ui-dialog__desc">{description}</p> : null}
        <div className="ui-dialog__body">{children}</div>
        {footer ? <footer className="ui-dialog__foot">{footer}</footer> : null}
      </div>
    </div>
  );
}
