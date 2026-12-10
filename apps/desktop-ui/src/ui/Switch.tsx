export interface SwitchProps {
  checked: boolean;
  onChange: (checked: boolean) => void;
  /** Visible label; omitted only when the caller supplies `ariaLabel`. */
  label?: string;
  ariaLabel?: string;
  disabled?: boolean;
  id?: string;
  name?: string;
  className?: string;
}

/**
 * F-070 primitive: a real `role="switch"` button, so Space/Enter and the
 * exposed `aria-checked` state come from the platform rather than from a
 * styled checkbox. The 32px row height matches the neighbouring controls.
 */
export function Switch({
  checked,
  onChange,
  label,
  ariaLabel,
  disabled = false,
  id,
  name,
  className,
}: SwitchProps) {
  const classes = ["ui-switch", className ?? ""].filter(Boolean).join(" ");

  return (
    <button
      type="button"
      id={id}
      name={name}
      role="switch"
      aria-checked={checked}
      aria-label={ariaLabel}
      disabled={disabled}
      className={classes}
      onClick={() => onChange(!checked)}
    >
      <span className="ui-switch__track" aria-hidden="true">
        <span className="ui-switch__thumb" />
      </span>
      {label ? <span className="ui-switch__label">{label}</span> : null}
    </button>
  );
}
