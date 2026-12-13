import { useState } from "react";

type Props = {
  userId: string;
  problems: string[];
  busy: boolean;
  onSave: (name: string, description: string) => Promise<void>;
};

export function SavePanel({ userId, problems, busy, onSave }: Props) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const canSave = name.trim().length > 0 && problems.length === 0 && !busy;

  return (
    <form
      className="save"
      onSubmit={async (e) => {
        e.preventDefault();
        if (!canSave) return;
        await onSave(name.trim(), description.trim());
        setName("");
        setDescription("");
      }}
    >
      <input
        aria-label="Configuration name"
        placeholder="Name, e.g. Carbon hotspots"
        maxLength={100}
        value={name}
        onChange={(e) => setName(e.target.value)}
      />
      <textarea
        aria-label="Description (optional)"
        placeholder="Description (optional)"
        maxLength={500}
        rows={2}
        value={description}
        onChange={(e) => setDescription(e.target.value)}
      />
      {problems.length > 0 && (
        <ul className="problems">
          {problems.map((p) => (
            <li key={p}>{p}</li>
          ))}
        </ul>
      )}
      <button type="submit" disabled={!canSave}>
        Save as new configuration
      </button>
      <p className="muted small">Saved privately as {userId}. You can share it afterwards.</p>
    </form>
  );
}
