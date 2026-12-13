import type { ReactNode } from "react";
import type { DatasetField } from "../config/fields";
import { type FieldRange, validateBody } from "../config/stops";
import type { useConfigurations } from "../hooks/useConfigurations";
import { ColumnsEditor } from "./ColumnsEditor";
import { ConfigPicker } from "./ConfigPicker";
import { SavePanel } from "./SavePanel";
import { SharePanel } from "./SharePanel";
import { SymbologyEditor } from "./SymbologyEditor";

type Props = {
  state: ReturnType<typeof useConfigurations>;
  userId: string;
  fields: DatasetField[];
  getRange: (field: string) => Promise<FieldRange>;
};

export function ConfigPanel({ state, userId, fields, getRange }: Props) {
  const { saved, draft, isDirty } = state;
  const numericFields = fields.filter((f) => f.numeric);

  return (
    <aside className="panel" aria-label="Display settings">
      <Section title="Configuration">
        <ConfigPicker
          saved={saved}
          mine={state.mine}
          shared={state.shared}
          isDirty={isDirty}
          disabled={state.busy}
          onOpen={(id) => void state.openById(id)}
        />
        {saved?.description && <p className="muted small">{saved.description}</p>}
        {isDirty && (
          <div className="dirty">
            <span>Unsaved changes (previewing on the map)</span>
            <button type="button" className="link" onClick={state.resetDraft}>
              Reset
            </button>
          </div>
        )}
        {state.notice && (
          <div className={`notice ${state.notice.kind}`} role={state.notice.kind === "error" ? "alert" : "status"}>
            {state.notice.lines.map((line) => (
              <div key={line}>{line}</div>
            ))}
            <button type="button" className="icon" aria-label="Dismiss" onClick={() => state.setNotice(null)}>
              ×
            </button>
          </div>
        )}
      </Section>

      {draft && fields.length > 0 && (
        <>
          <Section title="Map symbology">
            <SymbologyEditor
              value={draft.symbolConfig}
              numericFields={numericFields}
              getRange={getRange}
              onChange={(kind, next) =>
                state.setDraft((prev) => prev && { ...prev, symbolConfig: { ...prev.symbolConfig, [kind]: next } })
              }
            />
          </Section>
          <Section title="Table columns">
            <ColumnsEditor
              columns={draft.tableConfig.columns}
              fields={fields}
              onChange={(columns) => state.setDraft((prev) => prev && { ...prev, tableConfig: { columns } })}
            />
          </Section>
          <Section title="Save">
            <SavePanel userId={userId} problems={validateBody(draft)} busy={state.busy} onSave={state.saveAs} />
          </Section>
        </>
      )}

      {saved && (
        <Section title="Share">
          <SharePanel
            config={saved}
            userId={userId}
            isDirty={isDirty}
            busy={state.busy}
            onPublish={state.publish}
          />
        </Section>
      )}
    </aside>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="panel-section">
      <h2>{title}</h2>
      {children}
    </section>
  );
}
