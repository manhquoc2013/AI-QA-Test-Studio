/**
 * `<SkillsPanel/>` — the export F-072's settings shell mounts (M-019 OD-1).
 *
 * This module owns no state and no route: it is the stable name a sibling
 * module imports, so moving the section between shells never touches the
 * install/upgrade surface built here.
 */
import { SkillsSection, type SkillsSectionProps } from "./SkillsSection";

export function SkillsPanel(props: SkillsSectionProps) {
  return <SkillsSection {...props} />;
}

export default SkillsPanel;
