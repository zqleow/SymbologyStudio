import { useEffect, useState } from "react";

type Props = {
  value: number;
  onChange: (value: number) => void;
  min?: number;
  max?: number;
  step?: number | "any";
  "aria-label": string;
};

/** Number field that lets the user type freely and only commits valid numbers. */
export function NumberInput({ value, onChange, ...rest }: Props) {
  const [text, setText] = useState(String(value));

  useEffect(() => {
    if (Number(text) !== value) setText(String(value));
  }, [value]);

  return (
    <input
      type="number"
      step={rest.step ?? "any"}
      min={rest.min}
      max={rest.max}
      aria-label={rest["aria-label"]}
      value={text}
      onChange={(event) => {
        setText(event.target.value);
        const next = event.target.valueAsNumber;
        if (Number.isFinite(next)) onChange(next);
      }}
    />
  );
}
