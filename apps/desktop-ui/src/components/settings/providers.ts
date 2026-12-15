/**
 * Model provider catalog + draft validation (F-057/F-058, ADR-017).
 *
 * The UI offers a preset dropdown and a fully custom option. Presets only
 * prefill the form; every provider is stored as the same record shape, so a
 * custom OpenAI-compatible endpoint behaves exactly like a known one.
 */

export type ProviderPresetId =
  | "openai"
  | "anthropic"
  | "google"
  | "azure"
  | "openrouter"
  | "kilo"
  | "freellmapi"
  | "ollama"
  | "custom";

export interface ProviderPreset {
  readonly id: ProviderPresetId;
  readonly label: string;
  /** Empty for `custom` and for presets that need the user to fill a host. */
  readonly baseUrl: string;
  /** Suggestion list only; the model field stays free text. */
  readonly models: readonly string[];
  /** A local runtime (Ollama) needs no API key. */
  readonly requiresKey: boolean;
  /** A caveat the form shows under the select; free tiers carry one. */
  readonly note?: string;
}

export const PROVIDER_PRESETS: readonly ProviderPreset[] = [
  {
    id: "openai",
    label: "OpenAI",
    baseUrl: "https://api.openai.com/v1",
    models: ["gpt-4o", "gpt-4o-mini", "gpt-4.1", "o4-mini"],
    requiresKey: true,
  },
  {
    id: "anthropic",
    label: "Anthropic",
    baseUrl: "https://api.anthropic.com/v1",
    models: ["claude-3-7-sonnet-latest", "claude-3-5-haiku-latest"],
    requiresKey: true,
  },
  {
    id: "google",
    label: "Google Gemini",
    baseUrl: "https://generativelanguage.googleapis.com/v1beta/openai",
    models: ["gemini-2.0-flash", "gemini-1.5-pro"],
    requiresKey: true,
  },
  {
    id: "azure",
    label: "Azure OpenAI",
    baseUrl: "https://your-resource.openai.azure.com/openai/v1",
    models: ["gpt-4o"],
    requiresKey: true,
  },
  {
    id: "openrouter",
    label: "OpenRouter",
    baseUrl: "https://openrouter.ai/api/v1",
    models: ["openai/gpt-4o", "anthropic/claude-3.7-sonnet"],
    requiresKey: true,
  },
  {
    // The Kilo AI Gateway is a drop-in /chat/completions endpoint; models are
    // namespaced strings ("<vendor>/<model>") on the same key. The default is
    // the gateway's own free router (`kilo-auto/free`, isFree: true in its
    // /models answer), so a first connection costs no credits.
    id: "kilo",
    label: "Kilo AI Gateway",
    baseUrl: "https://ai-gateway.kilo.ai/api/v1",
    models: [
      "kilo-auto/free",
      "meta/muse-ember-1.1:free",
      "anthropic/claude-sonnet-4.5",
    ],
    requiresKey: true,
    note: "Model miễn phí: “Auto Free” xoay qua các model free, không cần credit. Nhà cung cấp upstream có thể ghi lại prompt để cải thiện dịch vụ — đừng gửi dữ liệu nhạy cảm; đổi sang model trả phí khi chạy thật.",
  },
  {
    // FreeLLMAPI is a self-hosted OpenAI-compatible router in front of many
    // free-tier providers, reachable at http://127.0.0.1:3001/v1 (or
    // http://127.0.0.1:31415/v1 for its desktop tray app) with one unified
    // `freellmapi-…` key. Model "auto" lets the router pick and fail over.
    id: "freellmapi",
    label: "FreeLLMAPI (router cục bộ)",
    baseUrl: "http://127.0.0.1:3001/v1",
    models: ["auto", "auto:fast", "auto:smart"],
    requiresKey: true,
    note: "Router tự host: một khoá freellmapi-… dùng chung cho các nhà cung cấp miễn phí; model “auto” tự chọn và tự chuyển khi nhà cung cấp upstream trả 429/5xx. Dán thẳng khoá API khi thêm nhà cung cấp — khoá vào kho bảo mật của hệ điều hành và không xem lại được. Bản desktop (khay hệ thống) lắng nghe ở cổng 31415 — sửa base URL nếu dùng bản đó. Chỉ để thử nghiệm cá nhân; nhà cung cấp upstream có thể ghi lại prompt.",
  },
  {
    id: "ollama",
    label: "Ollama (máy cục bộ)",
    baseUrl: "http://127.0.0.1:11434/v1",
    models: ["qwen2.5:7b", "llama3.1:8b"],
    requiresKey: false,
  },
  {
    id: "custom",
    label: "Tùy chỉnh (OpenAI-compatible)",
    baseUrl: "",
    models: [],
    requiresKey: false,
  },
];

export interface ProviderDraft {
  presetId: ProviderPresetId;
  name: string;
  baseUrl: string;
  /** The default model: always ``models[0]`` when it is not empty. */
  model: string;
  /** Every model this endpoint serves, default first. */
  models: string[];
  apiKey: string;
  /** Existing record headers, preserved across an edit instead of reset to {}. */
  headers: Record<string, unknown>;
}

export interface ProviderValidation {
  ok: boolean;
  /** Field name -> Vietnamese error message. */
  errors: Record<"name" | "baseUrl" | "model" | "apiKey", string>;
}

/** The service refuses more than this per record (`providers.MAX_MODELS`). */
export const MAX_MODELS = 20;

/** The service's provider-id grammar: `p-<slug>`, at most 40 characters total. */
export const MAX_PROVIDER_ID = 40;
export const PROVIDER_ID_PATTERN = /^[a-z0-9][a-z0-9-]{0,39}$/;

export function isValidProviderId(id: string): boolean {
  return id.length <= MAX_PROVIDER_ID && PROVIDER_ID_PATTERN.test(id);
}

/**
 * A stable, URL-safe id from the display name: the record id is the PUT path key,
 * so it is slugged once and reused on a re-save of the same name. The slug is
 * capped so the `p-` prefix still fits inside the service's 40-char id.
 */
export function providerId(name: string): string {
  const slug = name
    .trim()
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/g, "d")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, MAX_PROVIDER_ID - 2)
    .replace(/-+$/g, "");
  return slug.length > 0 ? `p-${slug}` : `p-${Date.now().toString(36)}`;
}

/**
 * GET masks `secret_ref` to `{$secret, is_set}`; only a plain string is a ref.
 * Anything else means "unchanged" and must never be echoed back as a value.
 */
export function plainSecretRef(value: unknown): string {
  return typeof value === "string" ? value : "";
}

/** A text field of model names (comma, semicolon or newline) -> a clean list. */
export function splitModels(text: string): string[] {
  const out: string[] = [];
  for (const part of text.split(/[,;\n]/)) {
    const name = part.trim();
    if (name.length > 0 && !out.includes(name)) {
      out.push(name);
    }
  }
  return out;
}

/** Change the default model; ``models[0]`` follows it, no duplicates. */
export function withDefaultModel(draft: ProviderDraft, model: string): ProviderDraft {
  const name = model.trim();
  // Everything except the new default, the old default included: changing which
  // model is default must never drop a model the provider serves.
  const rest = draft.models.filter((item) => item !== name);
  return { ...draft, model, models: name.length > 0 ? [name, ...rest] : rest };
}

/** Extra models come from one text field; the default keeps the first slot. */
export function withExtraModels(draft: ProviderDraft, text: string): ProviderDraft {
  const name = draft.model.trim();
  const extras = splitModels(text).filter((item) => item !== name);
  return { ...draft, models: name.length > 0 ? [name, ...extras] : extras };
}

/** The list the record carries: default first, bounded. */
export function recordModels(draft: ProviderDraft): string[] {
  return draft.models.slice(0, MAX_MODELS);
}

/**
 * A base URL typed or pasted by hand decides the preset.
 *
 * The preset is otherwise only a label, so without this the form can say
 * "OpenAI" while the record points at the Kilo gateway — and the model picker
 * then offers the wrong catalogue. Matching the URL keeps the two honest.
 */
export function withBaseUrl(draft: ProviderDraft, baseUrl: string): ProviderDraft {
  const trimmed = baseUrl.trim().replace(/\/+$/, "");
  const match = PROVIDER_PRESETS.find(
    (preset) => preset.baseUrl.length > 0 && preset.baseUrl === trimmed,
  );
  if (match === undefined) {
    return { ...draft, baseUrl };
  }
  if (match.id === draft.presetId) {
    return { ...draft, baseUrl };
  }
  // A different provider means a different model catalogue: switching the
  // endpoint drops the previous provider's chosen ids instead of carrying them
  // under the new host.
  const first = match.models[0] ?? "";
  return {
    ...draft,
    baseUrl,
    presetId: match.id,
    model: first,
    models: first.length > 0 ? [first] : [],
  };
}

/** The preset whose endpoint this draft uses, if any (drives hints and notes). */
export function presetOfDraft(draft: ProviderDraft): ProviderPreset | undefined {
  const trimmed = draft.baseUrl.trim().replace(/\/+$/, "");
  return PROVIDER_PRESETS.find(
    (preset) => preset.baseUrl.length > 0 && preset.baseUrl === trimmed,
  );
}

/**
 * Toggle one model the provider itself offers into the record's list.
 *
 * The default is never removed here — it is chosen in its own field — and the
 * list stays bounded, so a catalogue with hundreds of ids cannot overflow the
 * record by clicking down it.
 */
export function withModelToggled(draft: ProviderDraft, name: string): ProviderDraft {
  const model = name.trim();
  if (model.length === 0 || model === draft.model.trim()) {
    return draft;
  }
  if (draft.models.includes(model)) {
    return { ...draft, models: draft.models.filter((item) => item !== model) };
  }
  if (draft.models.length >= MAX_MODELS) {
    return draft;
  }
  return { ...draft, models: [...draft.models, model] };
}

export function presetFor(id: ProviderPresetId): ProviderPreset {
  const found = PROVIDER_PRESETS.find((preset) => preset.id === id);
  if (!found) {
    throw new Error(`unknown provider preset: ${id}`);
  }
  return found;
}

/**
 * The masked preview of a key being typed or already saved: first 3 … last 3
 * characters for a key long enough that those six reveal nothing useful; a
 * short value is reduced to a bare placeholder. The middle is never part of the
 * string, so the preview cannot be turned back into the key.
 */
export function maskKeyPreview(value: string): string {
  const trimmed = value.trim();
  if (trimmed.length === 0) {
    return "";
  }
  if (trimmed.length < 10) {
    return "•••";
  }
  return `${trimmed.slice(0, 3)}…${trimmed.slice(-3)}`;
}

export function emptyDraft(): ProviderDraft {
  return draftForPreset("openai", "");
}

/**
 * Prefill a draft for a preset. A name the person typed is kept; a name that is
 * only another preset's label is replaced, so switching from OpenAI to the Kilo
 * gateway never saves a Kilo endpoint under the name "OpenAI".
 */
export function draftForPreset(
  id: ProviderPresetId,
  currentName: string,
): ProviderDraft {
  const preset = presetFor(id);
  const typed = currentName.trim();
  const keepName =
    typed.length > 0 && !PROVIDER_PRESETS.some((other) => other.label === typed);
  const first = preset.models[0] ?? "";
  return {
    presetId: id,
    name: keepName ? typed : preset.label,
    baseUrl: preset.baseUrl,
    model: first,
    models: first.length > 0 ? [first] : [],
    apiKey: "",
    headers: {},
  };
}

function isLocalHost(hostname: string): boolean {
  // WHATWG URL keeps IPv6 brackets in `hostname` (`[::1]`).
  const host =
    hostname.startsWith("[") && hostname.endsWith("]")
      ? hostname.slice(1, -1)
      : hostname;
  return (
    host === "localhost" ||
    host === "127.0.0.1" ||
    host === "::1" ||
    host.endsWith(".local")
  );
}

/**
 * Validate a provider draft before it can be saved. Rejects credentials or a
 * path smuggled into the base URL, requires https off-box, and requires a key
 * for hosted presets.
 */
export function validateProvider(
  draft: ProviderDraft,
  /**
   * An edit reopens a saved record whose credential the list never echoes back,
   * so an empty key field means "keep the stored one" — not "missing".
   */
  options: { keyStored?: boolean } = {},
): ProviderValidation {
  const errors: ProviderValidation["errors"] = {
    name: "",
    baseUrl: "",
    model: "",
    apiKey: "",
  };
  const preset = presetFor(draft.presetId);

  if (draft.name.trim().length === 0) {
    errors.name = "Nhập tên hiển thị cho nhà cung cấp.";
  } else if (!isValidProviderId(providerId(draft.name))) {
    errors.name = `Mã nhà cung cấp vượt quá ${MAX_PROVIDER_ID} ký tự.`;
  }
  if (draft.model.trim().length === 0) {
    errors.model = "Nhập tên model sẽ dùng cho các agent.";
  } else if (draft.models.length > MAX_MODELS) {
    errors.model = `Tối đa ${MAX_MODELS} model cho một nhà cung cấp.`;
  }

  const rawUrl = draft.baseUrl.trim();
  let local = false;
  if (rawUrl.length === 0) {
    errors.baseUrl = "Nhập base URL của endpoint.";
  } else {
    let url: URL | null = null;
    try {
      url = new URL(rawUrl);
      local = isLocalHost(url.hostname);
    } catch {
      errors.baseUrl = "Base URL không hợp lệ.";
    }
    if (url) {
      if (url.username || url.password) {
        errors.baseUrl = "Không đặt tài khoản/mật khẩu trong URL.";
      } else if (url.protocol !== "https:" && !isLocalHost(url.hostname)) {
        errors.baseUrl = "Dùng https, hoặc http chỉ với máy cục bộ.";
      } else if (url.search || url.hash) {
        errors.baseUrl = "Base URL không chứa query hoặc fragment.";
      } else if (url.pathname === "/" || url.pathname === "") {
        errors.baseUrl = "Thêm đường dẫn API, thường là /v1.";
      }
    }
  }

  // A credential never reaches the settings database (AC-13), and the form only
  // takes the key itself: the person pastes the API key, the save handler hands
  // it to PUT /models/providers/{id}/secret, the OS credential store keeps the
  // value and the record keeps only the keyring:// reference that comes back.
  // Reference strings (env://, keyring://) are refused as typed input.
  const ref = draft.apiKey.trim();
  if (preset.requiresKey && ref.length === 0 && options.keyStored !== true) {
    errors.apiKey = "Dán thẳng khoá API (sẽ lưu vào kho bảo mật của hệ điều hành).";
  } else if (ref.includes("://")) {
    errors.apiKey =
      "Nhập thẳng khoá API — không dùng tham chiếu env:// hay keyring://. Khoá được lưu trong kho bảo mật và không xem lại được.";
  } else if (ref.length > 0 && ref.length < 8) {
    errors.apiKey = "Khoá quá ngắn — dán đủ khoá API.";
  }
  if (!local && draft.presetId === "ollama") {
    errors.baseUrl = "Ollama chỉ chạy trên máy cục bộ.";
  }

  const ok = Object.values(errors).every((message) => message.length === 0);
  return { ok, errors };
}

/** True when a saved provider record can serve a role without an extra prompt. */
export function canUseProvider(draft: ProviderDraft): boolean {
  return validateProvider(draft).ok;
}
