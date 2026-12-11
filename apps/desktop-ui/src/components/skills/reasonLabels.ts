/**
 * Reason-code labels (M-019 closed reason sets).
 *
 * `skillsSettings.ts` owns the map because it is the module the acceptance
 * oracle imports with bare Node (no relative-module resolution). This file is
 * the name the panel and the client use, so a component never re-spells a
 * reason code: one map, two import paths.
 */
export {
  REJECTION_LABELS,
  installRefusalText,
  levelLabel,
  rejectionLabel,
} from "./skillsSettings";
