/**
 * F-059 role -> model bindings: pure draft shape, validation and wire payload.
 *
 * The service replaces the whole map on every PUT and a `null` entry unbinds a
 * role, so the panel keeps one draft per role and converts the whole thing at
 * once. Kept out of the component so the rules the server enforces (known
 * provider, non-empty model, max_tokens 1..32768, fallback on another provider)
 * are testable without a browser.
 */
import type { RoleBinding } from "../../api/models";

export interface RoleInfo {
  id: string;
  label: string;
  hint: string;
}

/** Pinned by the service (`app/models/bindings.py:ROLES`), in the same order. */
export const ROLE_INFOS: ReadonlyArray<RoleInfo> = [
  {
    id: "test_architect",
    label: "Kiến trúc sư test",
    hint: "Đọc yêu cầu và soạn kịch bản kiểm thử.",
  },
  {
    id: "analyzer",
    label: "Phân tích",
    hint: "Phân tích kết quả chạy và điểm thất bại.",
  },
  {
    id: "optimizer",
    label: "Tối ưu",
    hint: "Đề xuất chỉnh sửa để luồng kiểm thử ổn định hơn.",
  },
  {
    id: "runner_healer",
    label: "Chạy & chữa lỗi",
    hint: "Chạy kịch bản và tự sửa bước hỏng.",
  },
  {
    id: "orchestrator",
    label: "Điều phối",
    hint: "Chia việc và tổng hợp kết quả giữa các vai trò.",
  },
];

/** Service range (`MAX_TOKENS_RANGE`); an empty field means "not set". */
export const MAX_TOKENS_MIN = 1;
export const MAX_TOKENS_MAX = 32768;

export interface BindingDraft {
  /** The provider id, or "" when the role is unbound. */
  providerId: string;
  model: string;
  /** Text field value; "" = no explicit budget. */
  maxTokens: string;
  /** Fallback provider id, or "" when there is none. */
  fallbackProviderId: string;
  fallbackModel: string;
}

export type BindingDrafts = Record<string, BindingDraft>;

export interface ProviderChoice {
  id: string;
  name: string;
  models: ReadonlyArray<string>;
  /** False when its credential ref does not currently open to a value. */
  secretReady?: boolean;
}

/** Used only until the service answers with its own `roles` list. */
export const DEFAULT_ROLE_IDS: ReadonlyArray<string> = ROLE_INFOS.map((role) => role.id);

/** The label/hint for a role id; an unknown id is shown under its own name. */
export function roleInfo(id: string): RoleInfo {
  return ROLE_INFOS.find((role) => role.id === id) ?? { id, label: id, hint: "" };
}

export function emptyBindingDraft(): BindingDraft {
  return {
    providerId: "",
    model: "",
    maxTokens: "",
    fallbackProviderId: "",
    fallbackModel: "",
  };
}

/** The service's map -> editable drafts; a missing role becomes an unbound draft. */
export function draftsFromMap(
  map: Record<string, RoleBinding | null | undefined> | null | undefined,
  roleIds: ReadonlyArray<string> = DEFAULT_ROLE_IDS,
): BindingDrafts {
  const drafts: BindingDrafts = {};
  for (const roleId of roleIds) {
    const saved = map?.[roleId] ?? null;
    drafts[roleId] =
      saved === null
        ? emptyBindingDraft()
        : {
            providerId: saved.provider_id,
            model: saved.model,
            maxTokens:
              saved.max_tokens === null || saved.max_tokens === undefined
                ? ""
                : String(saved.max_tokens),
            fallbackProviderId: saved.fallback?.provider_id ?? "",
            fallbackModel: saved.fallback?.model ?? "",
          };
  }
  return drafts;
}

/** The models a provider offers; a record without `models` falls back to `[model]`. */
export function modelsOf(provider: {
  model?: string;
  models?: ReadonlyArray<string>;
}): string[] {
  const list = Array.isArray(provider.models) ? provider.models : [];
  if (list.length > 0) return Array.from(new Set(list));
  return typeof provider.model === "string" && provider.model.trim().length > 0
    ? [provider.model]
    : [];
}

/**
 * The model choices for a select whose current value may be a saved id the
 * provider no longer lists (its `models` was edited after the binding was
 * written). The current value stays first-class in the list, so the select
 * shows what is actually saved instead of silently displaying another option.
 */
export function modelOptions(
  models: ReadonlyArray<string>,
  current: string,
): string[] {
  const list = Array.from(models);
  const value = current.trim();
  if (value !== "" && !list.includes(value)) return [...list, value];
  return list;
}

/**
 * Switching the provider resets the model to that provider's first model
 * (a Kilo id must never stay selected under an OpenAI provider), and drops a
 * fallback that would now repeat the primary provider.
 */
export function withRoleProvider(
  draft: BindingDraft,
  providerId: string,
  providers: ReadonlyArray<ProviderChoice>,
): BindingDraft {
  if (providerId === "") {
    return emptyBindingDraft();
  }
  const provider = providers.find((item) => item.id === providerId);
  const models = provider ? modelsOf(provider) : [];
  const model = models.includes(draft.model) ? draft.model : (models[0] ?? "");
  const fallbackProviderId =
    draft.fallbackProviderId === providerId ? "" : draft.fallbackProviderId;
  const fallbackModels = modelsOf(
    providers.find((item) => item.id === fallbackProviderId) ?? {},
  );
  const fallbackModel =
    fallbackProviderId === ""
      ? ""
      : fallbackModels.includes(draft.fallbackModel)
        ? draft.fallbackModel
        : (fallbackModels[0] ?? "");
  return { ...draft, providerId, model, fallbackProviderId, fallbackModel };
}

/** Switching the fallback provider picks its first model and keeps the primary apart. */
export function withFallbackProvider(
  draft: BindingDraft,
  providerId: string,
  providers: ReadonlyArray<ProviderChoice>,
): BindingDraft {
  if (providerId === "" || providerId === draft.providerId) {
    return { ...draft, fallbackProviderId: "", fallbackModel: "" };
  }
  const fallbackModels = modelsOf(
    providers.find((item) => item.id === providerId) ?? {},
  );
  const fallbackModel = fallbackModels.includes(draft.fallbackModel)
    ? draft.fallbackModel
    : (fallbackModels[0] ?? "");
  return { ...draft, fallbackProviderId: providerId, fallbackModel };
}

export interface BindingErrors {
  model?: string;
  maxTokens?: string;
  fallbackModel?: string;
}

/**
 * What the server would refuse, caught before the request: the service's own
 * `validate_binding` is the authority; this only spares a round trip and names
 * the field. An unbound role (providerId "") is always valid — that is the
 * legitimate "not assigned yet" state.
 */
export function validateBindingDraft(
  draft: BindingDraft,
  providers: ReadonlyArray<ProviderChoice>,
  options: { providersLoading?: boolean } = {},
): BindingErrors {
  const errors: BindingErrors = {};
  if (draft.providerId === "") return errors;

  // While the provider list is still in flight the drafts name records we have
  // not seen yet; flagging them would flash a false "provider is gone" error.
  const loading = options.providersLoading === true;
  if (draft.model.trim() === "") {
    errors.model = "Chọn hoặc nhập model cho vai trò này.";
  } else if (!loading && !providers.some((item) => item.id === draft.providerId)) {
    errors.model = "Nhà cung cấp đã chọn không còn trong danh sách.";
  }

  const budget = draft.maxTokens.trim();
  if (budget !== "") {
    if (!/^\d+$/.test(budget)) {
      errors.maxTokens = "max_tokens phải là số nguyên.";
    } else {
      const value = Number(budget);
      if (value < MAX_TOKENS_MIN || value > MAX_TOKENS_MAX) {
        errors.maxTokens = `max_tokens trong khoảng ${MAX_TOKENS_MIN}..${MAX_TOKENS_MAX}.`;
      }
    }
  }

  if (draft.fallbackProviderId !== "") {
    if (draft.fallbackProviderId === draft.providerId) {
      errors.fallbackModel = "Fallback phải dùng nhà cung cấp khác với chính.";
    } else if (
      !loading &&
      !providers.some((item) => item.id === draft.fallbackProviderId)
    ) {
      errors.fallbackModel = "Nhà cung cấp fallback không còn trong danh sách.";
    } else if (draft.fallbackModel.trim() === "") {
      errors.fallbackModel = "Chọn model cho fallback.";
    }
  }
  return errors;
}

export function validateBindingDrafts(
  drafts: BindingDrafts,
  providers: ReadonlyArray<ProviderChoice>,
  roleIds: ReadonlyArray<string> = DEFAULT_ROLE_IDS,
  options: { providersLoading?: boolean } = {},
): Record<string, BindingErrors> {
  const out: Record<string, BindingErrors> = {};
  for (const roleId of roleIds) {
    const errors = validateBindingDraft(
      drafts[roleId] ?? emptyBindingDraft(),
      providers,
      options,
    );
    if (Object.keys(errors).length > 0) out[roleId] = errors;
  }
  return out;
}

/** Roles that still have no provider assigned — the app's readiness gap. */
export function unboundRoles(
  drafts: BindingDrafts,
  roleIds: ReadonlyArray<string> = DEFAULT_ROLE_IDS,
): string[] {
  return roleIds.filter((roleId) => (drafts[roleId]?.providerId ?? "") === "");
}

/**
 * Drafts -> the PUT body. Every role is sent (the service replaces the whole
 * map), and an unbound role is an explicit `null`.
 */
export function bindingsPayload(
  drafts: BindingDrafts,
  roleIds: ReadonlyArray<string> = DEFAULT_ROLE_IDS,
): Record<string, RoleBinding | null> {
  const payload: Record<string, RoleBinding | null> = {};
  for (const roleId of roleIds) {
    const draft = drafts[roleId] ?? emptyBindingDraft();
    if (draft.providerId === "") {
      payload[roleId] = null;
      continue;
    }
    const budget = draft.maxTokens.trim();
    payload[roleId] = {
      provider_id: draft.providerId,
      model: draft.model.trim(),
      max_tokens: budget === "" ? null : Number(budget),
      fallback:
        draft.fallbackProviderId === ""
          ? null
          : {
              provider_id: draft.fallbackProviderId,
              model: draft.fallbackModel.trim(),
            },
    };
  }
  return payload;
}

/** A binding as the panel shows it in one line, e.g. "Kilo · kilo-auto/free". */
export function summaryOf(
  draft: BindingDraft,
  providers: ReadonlyArray<ProviderChoice>,
): string {
  if (draft.providerId === "") return "Chưa gán";
  const provider = providers.find((item) => item.id === draft.providerId);
  return `${provider?.name ?? draft.providerId} · ${draft.model || "chưa chọn model"}`;
}
