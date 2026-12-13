import { useMemo, useState } from "react";
import { moveColumn, setColumnVisible, toColumnRows } from "../config/columns";
import type { DatasetField } from "../config/fields";

type Props = {
  columns: string[];
  fields: DatasetField[];
  onChange: (columns: string[]) => void;
};

export function ColumnsEditor({ columns, fields, onChange }: Props) {
  const [filter, setFilter] = useState("");
  const rows = useMemo(() => toColumnRows(columns, fields), [columns, fields]);
  const needle = filter.trim().toLowerCase();
  const visibleRows = needle
    ? rows.filter((r) => r.name.toLowerCase().includes(needle) || r.alias.toLowerCase().includes(needle))
    : rows;

  return (
    <div className="columns">
      <input
        type="search"
        placeholder={`Filter ${fields.length} fields…`}
        aria-label="Filter fields"
        value={filter}
        onChange={(e) => setFilter(e.target.value)}
      />
      <p className="muted small">
        {columns.length} shown. Ticked fields appear in the table in this order.
      </p>
      <ul className="column-list">
        {visibleRows.map((row) => {
          const position = columns.indexOf(row.name);
          return (
            <li key={row.name} className={row.visible ? "shown" : undefined}>
              <label className="check">
                <input
                  type="checkbox"
                  checked={row.visible}
                  onChange={(e) => onChange(setColumnVisible(columns, row.name, e.target.checked))}
                />
                <span>
                  {row.alias}
                  {row.alias !== row.name && <span className="muted small"> {row.name}</span>}
                </span>
              </label>
              {row.visible && (
                <span className="move">
                  <button
                    type="button"
                    className="icon"
                    aria-label={`Move ${row.alias} up`}
                    disabled={position === 0}
                    onClick={() => onChange(moveColumn(columns, row.name, -1))}
                  >
                    ↑
                  </button>
                  <button
                    type="button"
                    className="icon"
                    aria-label={`Move ${row.alias} down`}
                    disabled={position === columns.length - 1}
                    onClick={() => onChange(moveColumn(columns, row.name, 1))}
                  >
                    ↓
                  </button>
                </span>
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
