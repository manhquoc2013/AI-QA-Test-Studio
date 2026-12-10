/**
 * F-070 primitive layer. One import surface for the workbench:
 *
 *   import { Button, TextInput, StateView } from "../../ui";
 *
 * Importing the barrel pulls `ui.css` in, which is where every primitive's
 * token-only styling lives. Components must not carry colour inline.
 */
import "./ui.css";

export { Button } from "./Button";
export type { ButtonProps, ButtonSize, ButtonVariant } from "./Button";

export { IconButton } from "./IconButton";
export type { IconButtonProps, IconButtonSize } from "./IconButton";

export { TextInput } from "./TextInput";
export type { TextInputProps, TextInputSize } from "./TextInput";

export { Select } from "./Select";
export type { SelectProps, SelectSize } from "./Select";

export { Switch } from "./Switch";
export type { SwitchProps } from "./Switch";

export { Field } from "./Field";
export type { FieldProps } from "./Field";

export { Badge } from "./Badge";
export type { BadgeProps, BadgeTone } from "./Badge";

export { Card } from "./Card";
export type { CardProps } from "./Card";

export { Tabs } from "./Tabs";
export type { TabItem, TabsProps } from "./Tabs";

export { Dialog } from "./Dialog";
export type { DialogProps } from "./Dialog";

export { Table } from "./Table";
export type { TableProps } from "./Table";

export { StateView } from "./StateView";
export type { StateViewProps, StateViewState } from "./StateView";
