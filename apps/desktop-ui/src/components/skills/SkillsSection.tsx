/**
 * Settings › Skills (M-019): install, effective source, shadowed copies, pins,
 * upgrade diff — the render half of F-067/F-068/F-069.
 *
 * All facts come from the pure model in `./skillsSettings`; writes go through
 * `./skillsClient` (`POST /skills/install`, `/upgrade/preview`,
 * `/upgrade/apply`, `DELETE /skills/{id}`, `PUT /skills/{id}/pin`). Apply stays
 * disabled until a diff has been previewed, so a click can never upgrade by
 * guesswork. `<SkillsPanel/>` is the named export F-072's shell mounts.
 */
import { useCallback, useEffect, useState } from "react";
import { Badge, Button, Field, Select, TextInput } from "../../ui";
import { runtimeConfig } from "../../runtime";
import {
  installRefusalText,
  rejectionLabel,
  rejectedRows,
  skillRows,
  type SkillRow,
} from "./skillsSettings";
import {
  applyUpgrade,
  installSkill,
  isRefusal,
  listSkills,
  pinSkill,
  previewUpgrade,
  reviewSkill,
  uninstallSkill,
  unpinSkill,
  type SkillConsent,
  type SkillDiff,
} from "./skillsClient";

export type SkillsSectionProps = {
  projectRoot?: string;
};

function asMessage(value: unknown): string {
  if (isRefusal(value)) return installRefusalText(value);
  return "";
}

export function SkillsSection({ projectRoot }: SkillsSectionProps) {
  const [payload, setPayload] = useState<unknown>(null);
  const [source, setSource] = useState("");
  const [scope, setScope] = useState("project");
  const [pinVersion, setPinVersion] = useState("");
  const [diff, setDiff] = useState<SkillDiff | null>(null);
  const [consent, setConsent] = useState<SkillConsent | null>(null);
  const [reviewedSource, setReviewedSource] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  const rows: SkillRow[] = skillRows(payload);
  const rejected = rejectedRows(payload);

  const refresh = useCallback(async () => {
    try {
      const result = await listSkills(projectRoot, runtimeConfig());
      if (isRefusal(result)) {
        setMessage(installRefusalText(result));
        return;
      }
      setPayload(result);
    } catch (cause) {
      setMessage(
        cause instanceof Error ? cause.message : "Không đọc được danh sách skills.",
      );
    }
  }, [projectRoot]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  async function run(action: () => Promise<unknown>) {
    setBusy(true);
    setMessage("");
    try {
      const result = await action();
      const refusal = asMessage(result);
      if (refusal) setMessage(refusal);
      await refresh();
      return result;
    } catch (cause) {
      setMessage(
        cause instanceof Error
          ? cause.message
          : "Không gọi được dịch vụ skills.",
      );
      return null;
    } finally {
      setBusy(false);
    }
  }

  const options = { scope, projectRoot };
  const reviewed = consent !== null && consent.status === "ready" && reviewedSource === source;
  // The digest rendered in the consent block is the one Import sends (N-1): with
  // no digest there is nothing to verify the staged copy against, so Import stays
  // shut even when the reviewed package is on screen.
  const consentDigest = (consent?.sha256 ?? "").trim();

  return (
    <section className="settings-stack">
      <div className="settings-row">
        <h3 className="settings-content__title">Skills</h3>
        <Badge tone="neutral">{rows.length} installed</Badge>
      </div>
      <p className="settings-note">
        Packages land in the selected level. Every install is staged, capped and
        checksum-verified before the previous copy is replaced.
      </p>

      <div className="settings-stack">
        <Field
          label="Package path"
          htmlFor="skills-source"
          hint="A skill directory or a .zip on this machine"
        >
          <TextInput
            id="skills-source"
            value={source}
            onChange={(event) => setSource(event.target.value)}
            placeholder="C:\\work\\skills\\my-skill"
          />
        </Field>
        <Field label="Scope" htmlFor="skills-scope">
          <Select
            id="skills-scope"
            value={scope}
            onChange={(event) => setScope(event.target.value)}
          >
            <option value="project">Project</option>
            <option value="workspace">Workspace</option>
          </Select>
        </Field>
        <div className="ui-actions">
          <input
            type="file"
            aria-label="Choose a skill package"
            onChange={(event) => {
              const file = event.target.files?.[0] as (File & { path?: string }) | undefined;
              if (file?.path) setSource(file.path);
            }}
          />
          <Button
            disabled={busy || source.trim().length === 0}
            onClick={() =>
              void run(async () => {
                const result = await reviewSkill(source, options, runtimeConfig());
                if (!isRefusal(result)) {
                  setConsent(result);
                  setReviewedSource(source);
                }
                return result;
              })
            }
          >
            Review
          </Button>
          <Button
            disabled={busy || !reviewed || consentDigest.length === 0}
            title={
              reviewed && consentDigest.length > 0
                ? "Install the reviewed package"
                : "Review the package first"
            }
            onClick={() =>
              void run(() => installSkill(source, consentDigest, options, runtimeConfig()))
            }
          >
            Import
          </Button>
        </div>
      </div>

      {consent ? (
        <div className="settings-stack">
          <h4 className="settings-content__title">
            Consent — {consent.skill_id ?? "unknown"} {consent.version ?? ""}
          </h4>
          <p className="settings-note">
            {consent.size_bytes} bytes, {consent.entry_count} entries, sha256{" "}
            <span className="ui-mono">{consent.sha256}</span>
          </p>
          <p className="settings-note">
            Requires MCP: {(consent.requires_mcp ?? []).join(", ") || "none"}
          </p>
          <p className="settings-note">
            Permissions: {JSON.stringify(consent.permissions ?? {})}
          </p>
          <pre className="ui-text-sm ui-text-3 ui-mono">
            {consent.prompt_excerpt || "(no prompt excerpt)"}
          </pre>
        </div>
      ) : null}

      {message ? (
        <p className="settings-note" role="alert">
          {message}
        </p>
      ) : null}

      <table className="ui-table">
        <thead>
          <tr>
            <th>Skill</th>
            <th>Version</th>
            <th>Effective</th>
            <th>Source</th>
            <th>Shadowed</th>
            <th>Pin</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id}>
              <td className="ui-mono ui-text-sm">{row.id}</td>
              <td className="ui-text-sm">{row.version}</td>
              <td className="ui-text-sm">{row.effectiveLabel}</td>
              <td className="ui-text-sm ui-text-3 ui-mono ui-table__truncate">{row.sourcePath}</td>
              <td className="ui-text-sm ui-text-3">{row.shadowedLabel}</td>
              <td className="ui-text-sm">{row.pinLabel}</td>
              <td>
                <div className="ui-actions">
                  <Button
                    disabled={busy || row.upgradeDisabled || source.trim().length === 0}
                    title={row.upgradeDisabled ? "Unpin before upgrading" : "Preview the diff"}
                    onClick={() => {
                      void run(async () => {
                        const result = await previewUpgrade(
                          row.id,
                          source,
                          options,
                          runtimeConfig(),
                        );
                        if (isRefusal(result)) {
                          setDiff(null);
                          return result;
                        }
                        setDiff(result);
                        return result;
                      });
                    }}
                  >
                    Preview upgrade
                  </Button>
                  <Button
                    disabled={busy || pinVersion.trim().length === 0}
                    title={`Pin ${row.id} to the version above`}
                    onClick={() =>
                      void run(() => pinSkill(row.id, pinVersion, options, runtimeConfig()))
                    }
                  >
                    Pin
                  </Button>
                  <Button
                    disabled={busy || !row.pinned}
                    onClick={() => void run(() => unpinSkill(row.id, options, runtimeConfig()))}
                  >
                    Unpin
                  </Button>
                  <Button
                    disabled={busy}
                    onClick={() =>
                      void run(() => uninstallSkill(row.id, options, runtimeConfig()))
                    }
                  >
                    Uninstall
                  </Button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <div className="settings-stack">
        <Field
          label="Pin a version"
          htmlFor="skills-pin"
          hint="A pinned skill keeps the copy at this version"
        >
          <TextInput
            id="skills-pin"
            value={pinVersion}
            onChange={(event) => setPinVersion(event.target.value)}
            placeholder="1.2.0"
          />
        </Field>
      </div>

      {diff ? (
        <div className="settings-stack">
          <div className="settings-row">
            <h4 className="settings-content__title">
              {diff.skill_id}: {diff.from_version} → {diff.to_version}
            </h4>
            <Badge tone="accent">{diff.files.length} file changes</Badge>
          </div>
          <ul className="ui-list">
            {diff.files.map((file) => (
              <li key={file.rel_path} className="ui-list__item">
                <span className="ui-mono ui-text-sm">{file.rel_path}</span>
                <span className="ui-text-sm ui-text-3">{file.change}</span>
              </li>
            ))}
          </ul>
          <ul className="ui-list">
            {diff.manifest_changes.map((change) => (
              <li key={change.field} className="ui-list__item">
                <span className="ui-mono ui-text-sm">{change.field}</span>
                <span className="ui-text-sm ui-text-3">
                  {String(change.before ?? "—")} → {String(change.after ?? "—")}
                </span>
              </li>
            ))}
          </ul>
          <div className="ui-actions">
            <Button
              disabled={busy || !diff.apply_token}
              onClick={() => {
                const pending = diff;
                if (!pending) return;
                void run(async () => {
                  const result = await applyUpgrade(pending, options, runtimeConfig());
                  if (!isRefusal(result)) setDiff(null);
                  return result;
                });
              }}
            >
              Apply to {diff.skill_id}
            </Button>
          </div>
        </div>
      ) : null}

      {rejected.length > 0 ? (
        <div className="settings-stack">
          <h4 className="settings-content__title">Rejected or shadowed declarations</h4>
          <ul className="ui-list">
            {rejected.map((row) => (
              <li key={`${row.id}-${row.level}-${row.path}`} className="ui-list__item">
                <span className="ui-mono ui-text-sm">{row.path}</span>
                <span className="ui-text-sm ui-text-3">
                  {rejectionLabel(row.reasonCode)} ({row.reasonCode})
                </span>
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </section>
  );
}

export default SkillsSection;
