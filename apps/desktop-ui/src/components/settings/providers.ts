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
  model: string;
  apiKey: string;
}

export interface ProviderValidation {
  ok: boolean;
  /** Field name -> Vietnamese error message. */
  errors: Record<"name" | "baseUrl" | "model" | "apiKey", string>;
}

export function presetFor(id: ProviderPresetId): ProviderPreset {
  const found = PROVIDER_PRESETS.find((preset) => preset.id === id);
  if (!found) {
    throw new Error(`unknown provider preset: ${id}`);
  }
  return found;
}

export function emptyDraft(): ProviderDraft {
  return draftForPreset("openai", "");
}

/** Prefill a draft for a preset; an existing name is kept when one is passed. */
export function draftForPreset(
  id: ProviderPresetId,
  currentName: string,
): ProviderDraft {
  const preset = presetFor(id);
  return {
    presetId: id,
    name: currentName.trim().length > 0 ? currentName : preset.label,
    baseUrl: preset.baseUrl,
    model: preset.models[0] ?? "",
    apiKey: "",
  };
}

function isLocalHost(hostname: string): boolean {
  return (
    hostname === "localhost" ||
    hostname === "127.0.0.1" ||
    hostname === "::1" ||
    hostname.endsWith(".local")
  );
}

/**
 * Validate a provider draft before it can be saved. Rejects credentials or a
 * path smuggled into the base URL, requires https off-box, and requires a key
 * for hosted presets.
 */
export function validateProvider(draft: ProviderDraft): ProviderValidation {
  const errors: ProviderValidation["errors"] = {
    name: "",
    baseUrl: "",
    model: "",
    apiKey: "",
  };
  const preset = presetFor(draft.presetId);

  if (draft.name.trim().length === 0) {
    errors.name = "Nhập tên hiển thị cho nhà cung cấp.";
  }
  if (draft.model.trim().length === 0) {
    errors.model = "Nhập tên model sẽ dùng cho các agent.";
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

  // A credential is never a literal in this product (AC-13): the form collects a
  // reference and the service resolves it when it calls the provider.
  const ref = draft.apiKey.trim();
  if (preset.requiresKey && ref.length === 0) {
    errors.apiKey = "Nhập tham chiếu khóa: env://TEN_BIEN hoặc keyring://…";
  } else if (ref.length > 0 && !/^(env|keyring):\/\/\S+$/.test(ref)) {
    errors.apiKey =
      "Chỉ nhận tham chiếu env://TEN_BIEN hoặc keyring://…, không dán khóa trực tiếp.";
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
