import { useState } from "react";
import type { ColorStop, SizeStop, SymbolConfig } from "../api/client";
import type { DatasetField } from "../config/fields";
import {
  COLOR_RAMPS,
  type FieldRange,
  rampStops,
  stopRange,
  suggestSizeStops,
} from "../config/stops";
import { NumberInput } from "./NumberInput";

type Props = {
  value: SymbolConfig;
  numericFields: DatasetField[];
  /** Replaces one variable. Callers apply it to the latest state, so a slow
   * "suggest from data" for size cannot overwrite a colour edit made meanwhile. */
  onChange: <K extends "size" | "color">(kind: K, next: SymbolConfig[K]) => void;
  getRange: (field: string) => Promise<FieldRange>;
};

const MAX_STOPS = 8;
const DEFAULT_RAMP = "Greens";

export function SymbologyEditor({ value, numericFields, onChange, getRange }: Props) {
  return (
    <>
      <SizeEditor
        variable={value.size ?? null}
        numericFields={numericFields}
        getRange={getRange}
        onChange={(size) => onChange("size", size)}
      />
      <ColorEditor
        variable={value.color ?? null}
        numericFields={numericFields}
        getRange={getRange}
        onChange={(color) => onChange("color", color)}
      />
    </>
  );
}

type Variable<S> = { field: string; stops: S[] };

type EditorProps<S> = {
  variable: Variable<S> | null;
  numericFields: DatasetField[];
  getRange: (field: string) => Promise<FieldRange>;
  onChange: (next: Variable<S> | null) => void;
};

/** Shared logic for size and colour: enable, choose field, suggest stops. */
function useVariableEditor<S extends { value: number }>(
  { variable, numericFields, getRange, onChange }: EditorProps<S>,
  suggest: (range: FieldRange) => S[],
) {
  const [loading, setLoading] = useState(false);

  const chooseField = async (field: string) => {
    setLoading(true);
    try {
      onChange({ field, stops: suggest(await getRange(field)) });
    } catch {
      onChange({ field, stops: suggest({ min: 0, max: 100 }) });
    } finally {
      setLoading(false);
    }
  };

  const toggle = (enabled: boolean) => {
    if (!enabled) onChange(null);
    else void chooseField(variable?.field ?? numericFields[0]?.name ?? "");
  };

  const updateStop = (index: number, patch: Partial<S>) => {
    if (!variable) return;
    const stops = variable.stops.map((s, i) => (i === index ? { ...s, ...patch } : s));
    onChange({ ...variable, stops });
  };

  const addStop = () => {
    if (!variable || variable.stops.length >= MAX_STOPS) return;
    const last = variable.stops[variable.stops.length - 1];
    const prev = variable.stops[variable.stops.length - 2];
    const gap = prev ? last.value - prev.value : 1;
    onChange({ ...variable, stops: [...variable.stops, { ...last, value: last.value + (gap || 1) }] });
  };

  const removeStop = (index: number) => {
    if (!variable || variable.stops.length <= 2) return;
    onChange({ ...variable, stops: variable.stops.filter((_, i) => i !== index) });
  };

  return { loading, chooseField, toggle, updateStop, addStop, removeStop };
}

function FieldPicker(props: {
  label: string;
  enabled: boolean;
  field: string | undefined;
  numericFields: DatasetField[];
  loading: boolean;
  onToggle: (enabled: boolean) => void;
  onField: (field: string) => void;
  onSuggest: () => void;
}) {
  return (
    <div className="variable-head">
      <label className="check">
        <input type="checkbox" checked={props.enabled} onChange={(e) => props.onToggle(e.target.checked)} />
        {props.label}
      </label>
      {props.enabled && (
        <div className="row">
          <select
            aria-label={`${props.label} field`}
            value={props.field}
            onChange={(e) => props.onField(e.target.value)}
          >
            {props.numericFields.map((f) => (
              <option key={f.name} value={f.name}>
                {f.alias}
              </option>
            ))}
          </select>
          <button type="button" className="secondary" onClick={props.onSuggest} disabled={props.loading}>
            {props.loading ? "Reading data…" : "Suggest from data"}
          </button>
        </div>
      )}
    </div>
  );
}

function SizeEditor(props: EditorProps<SizeStop>) {
  const { variable } = props;
  const editor = useVariableEditor(props, suggestSizeStops);
  return (
    <fieldset className="variable">
      <FieldPicker
        label="Vary size by"
        enabled={variable !== null}
        field={variable?.field}
        numericFields={props.numericFields}
        loading={editor.loading}
        onToggle={editor.toggle}
        onField={(f) => void editor.chooseField(f)}
        onSuggest={() => variable && void editor.chooseField(variable.field)}
      />
      {variable && (
        <StopTable
          headers={["Value", "Size (pt)"]}
          count={variable.stops.length}
          onAdd={editor.addStop}
          onRemove={editor.removeStop}
          renderRow={(i) => (
            <>
              <NumberInput
                aria-label={`Size stop ${i + 1} value`}
                value={variable.stops[i].value}
                onChange={(value) => editor.updateStop(i, { value })}
              />
              <NumberInput
                aria-label={`Size stop ${i + 1} size`}
                value={variable.stops[i].size}
                min={1}
                max={100}
                onChange={(size) => editor.updateStop(i, { size })}
              />
            </>
          )}
        />
      )}
    </fieldset>
  );
}

function ColorEditor(props: EditorProps<ColorStop>) {
  const { variable } = props;
  const [ramp, setRamp] = useState(DEFAULT_RAMP);
  const editor = useVariableEditor(props, (range) => rampStops(COLOR_RAMPS[ramp], range));

  return (
    <fieldset className="variable">
      <FieldPicker
        label="Vary colour by"
        enabled={variable !== null}
        field={variable?.field}
        numericFields={props.numericFields}
        loading={editor.loading}
        onToggle={editor.toggle}
        onField={(f) => void editor.chooseField(f)}
        onSuggest={() => variable && void editor.chooseField(variable.field)}
      />
      {variable && (
        <>
          <div className="row ramp-row">
            <span className="muted">Colour ramp</span>
            <select
              aria-label="Colour ramp"
              value={ramp}
              onChange={(e) => {
                setRamp(e.target.value);
                props.onChange({
                  ...variable,
                  stops: rampStops(COLOR_RAMPS[e.target.value], stopRange(variable.stops)),
                });
              }}
            >
              {Object.keys(COLOR_RAMPS).map((name) => (
                <option key={name}>{name}</option>
              ))}
            </select>
            <span
              className="ramp-preview"
              style={{ background: `linear-gradient(90deg, ${variable.stops.map((s) => s.color).join(", ")})` }}
            />
          </div>
          <StopTable
            headers={["Value", "Colour"]}
            count={variable.stops.length}
            onAdd={editor.addStop}
            onRemove={editor.removeStop}
            renderRow={(i) => (
              <>
                <NumberInput
                  aria-label={`Colour stop ${i + 1} value`}
                  value={variable.stops[i].value}
                  onChange={(value) => editor.updateStop(i, { value })}
                />
                <input
                  type="color"
                  aria-label={`Colour stop ${i + 1} colour`}
                  value={variable.stops[i].color.slice(0, 7)}
                  onChange={(e) => editor.updateStop(i, { color: e.target.value })}
                />
              </>
            )}
          />
        </>
      )}
    </fieldset>
  );
}

function StopTable(props: {
  headers: [string, string];
  count: number;
  renderRow: (index: number) => React.ReactNode;
  onAdd: () => void;
  onRemove: (index: number) => void;
}) {
  return (
    <div className="stops">
      <div className="stops-grid stops-head">
        <span>{props.headers[0]}</span>
        <span>{props.headers[1]}</span>
        <span />
      </div>
      {Array.from({ length: props.count }, (_, i) => (
        <div className="stops-grid" key={i}>
          {props.renderRow(i)}
          <button
            type="button"
            className="icon"
            aria-label={`Remove stop ${i + 1}`}
            disabled={props.count <= 2}
            onClick={() => props.onRemove(i)}
          >
            ×
          </button>
        </div>
      ))}
      <button type="button" className="link" onClick={props.onAdd} disabled={props.count >= MAX_STOPS}>
        + Add stop
      </button>
    </div>
  );
}
