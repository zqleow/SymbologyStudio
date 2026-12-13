import { useState } from "react";
import type { ConfigurationRead } from "../api/client";
import { buildShareUrl } from "../config/shareLink";

type Props = {
  config: ConfigurationRead;
  userId: string;
  isDirty: boolean;
  busy: boolean;
  onPublish: (visibility: "unlisted" | "public") => Promise<void>;
};

const DESCRIPTIONS = {
  private: "Only you can see this configuration.",
  unlisted: "Anyone with the link can open it. It is not listed for other users.",
  public: "Listed for every user, and anyone with the link can open it.",
} as const;

export function SharePanel({ config, userId, isDirty, busy, onPublish }: Props) {
  const [copied, setCopied] = useState(false);
  const isOwner = config.ownerId === userId;
  const link = config.shareSlug && config.visibility !== "private"
    ? buildShareUrl(config.shareSlug, window.location.href)
    : null;

  const copy = async () => {
    if (!link) return;
    await navigator.clipboard.writeText(link);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1500);
  };

  return (
    <div className="share">
      <p>
        <span className={`pill ${config.visibility}`}>{config.isDefault ? "default" : config.visibility}</span>{" "}
        {config.isDefault
          ? "The standard configuration everyone starts with."
          : isOwner
            ? DESCRIPTIONS[config.visibility]
            : `Shared by ${config.ownerId}. Save a copy to make your own version.`}
      </p>

      {isOwner && config.visibility !== "public" && (
        <div className="row">
          {config.visibility === "private" && (
            <button type="button" className="secondary" disabled={busy} onClick={() => void onPublish("unlisted")}>
              Create share link
            </button>
          )}
          <button
            type="button"
            className="secondary"
            disabled={busy}
            onClick={() => {
              if (window.confirm("Publish to everyone? Shared configurations cannot be made private again."))
                void onPublish("public");
            }}
          >
            Publish to everyone
          </button>
        </div>
      )}

      {link && (
        <div className="row">
          <input readOnly aria-label="Share link" value={link} onFocus={(e) => e.target.select()} />
          <button type="button" className="secondary" onClick={() => void copy()}>
            {copied ? "Copied" : "Copy"}
          </button>
        </div>
      )}

      {isDirty && (link || isOwner) && (
        <p className="muted small">Sharing uses the saved version. Save your changes as a new configuration to share them.</p>
      )}
    </div>
  );
}
