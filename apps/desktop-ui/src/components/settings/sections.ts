/**
 * F-072 D-1 — prefix -> section map for the Configuration Center.
 *
 * The popup is a schema renderer: this module owns the only list of sections,
 * so a relabel is one line and no screen hard-codes a settings key. `models.` is
 * an alias of the provider section because the registered key is
 * `models.providers` (M-016), while the older `provider.` prefix stays mapped.
 */

export type SettingsSectionId =
  | "general"
  | "providers"
  | "reasoning"
  | "mcp"
  | "skills"
  | "advanced";

export interface SettingsSection {
  id: SettingsSectionId;
  label: string;
  description: string;
  /** Key prefixes this section owns; an unmapped prefix lands in the fallback. */
  prefixes: string[];
}

export const SETTINGS_SECTIONS: ReadonlyArray<SettingsSection> = [
  {
    id: "general",
    label: "Giao diện",
    description: "Ngôn ngữ, giao diện và hành vi mặc định của workbench.",
    prefixes: ["ui."],
  },
  {
    id: "providers",
    label: "Nhà cung cấp model",
    description: "Endpoint OpenAI-compatible và tham chiếu credential đã lưu.",
    prefixes: ["provider.", "models."],
  },
  {
    id: "reasoning",
    label: "Suy luận",
    description: "Mức suy nghĩ mặc định mà agent nhận khi task không tự chọn.",
    prefixes: ["reasoning."],
  },
  {
    id: "mcp",
    label: "MCP",
    description: "Chính sách bật/tắt server MCP do store giữ.",
    prefixes: ["mcp."],
  },
  {
    id: "skills",
    label: "Kỹ năng",
    description: "Hạn mức và lựa chọn kỹ năng của agent.",
    prefixes: ["skills."],
  },
];

/**
 * The fifth section is the fallback: a key whose prefix no section claims is
 * still reachable, edited by an operator and never silently dropped.
 */
export const FALLBACK_SECTION: SettingsSection = {
  id: "advanced",
  label: "Nâng cao",
  description: "Khoá chưa thuộc mục nào ở trên — chỉ dành cho người vận hành.",
  prefixes: [],
};

export function settingsSections(): ReadonlyArray<SettingsSection> {
  return [...SETTINGS_SECTIONS, FALLBACK_SECTION];
}

export function sectionFor(key: string): SettingsSection {
  const match = SETTINGS_SECTIONS.find((section) =>
    section.prefixes.some((prefix) => key.startsWith(prefix)),
  );
  return match ?? FALLBACK_SECTION;
}

export function sectionById(id: SettingsSectionId): SettingsSection {
  return settingsSections().find((section) => section.id === id) ?? FALLBACK_SECTION;
}

/** One pass over the schema: every declared item, bucketed by its section. */
export function groupBySection<T extends { key: string }>(
  items: ReadonlyArray<T>,
): Map<SettingsSectionId, T[]> {
  const groups = new Map<SettingsSectionId, T[]>();
  for (const item of items) {
    const id = sectionFor(item.key).id;
    const bucket = groups.get(id) ?? [];
    bucket.push(item);
    groups.set(id, bucket);
  }
  return groups;
}
