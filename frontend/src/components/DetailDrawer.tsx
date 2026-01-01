import React, { useEffect, useRef } from "react";
import { DigestItem } from "../hooks/useDigests";

interface DetailDrawerProps {
  digest: DigestItem | null;
  onClose: () => void;
}

export const DetailDrawer: React.FC<DetailDrawerProps> = ({ digest, onClose }) => {
  const closeButtonRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (digest && closeButtonRef.current) {
      closeButtonRef.current.focus();
    }
  }, [digest]);

  useEffect(() => {
    if (!digest) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [digest, onClose]);

  if (!digest) return null;

  const formattedDate = new Date(digest.created_at).toLocaleDateString();

  return (
    <div
      className="detail-drawer__overlay"
      style={{
        position: "fixed",
        inset: 0,
        background: "rgba(0,0,0,0.4)",
        zIndex: 1000,
      }}
      onClick={onClose}
    >
      <aside
        className="detail-drawer"
        role="dialog"
        aria-modal="true"
        aria-label="Digest details"
        style={{
          position: "fixed",
          right: 0,
          top: 0,
          bottom: 0,
          width: "480px",
          background: "#fff",
          padding: "2rem",
          overflowY: "auto",
          boxShadow: "-4px 0 16px rgba(0,0,0,0.15)",
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <button
          ref={closeButtonRef}
          className="detail-drawer__close"
          onClick={onClose}
          aria-label="Close drawer"
          style={{ position: "absolute", top: "1rem", right: "1rem", fontSize: "1.5rem", background: "none", border: "none", cursor: "pointer" }}
        >
          &times;
        </button>

        <h2 className="detail-drawer__title">
          {digest.article_title ?? "Digest Detail"}
        </h2>

        <p className="detail-drawer__summary">{digest.summary}</p>

        <div className="detail-drawer__meta">
          <div className="detail-drawer__confidence">
            Confidence: {Math.round(digest.confidence * 100)}%
          </div>
          <div className="detail-drawer__date">Published: {formattedDate}</div>
          <a
            className="detail-drawer__url"
            href={digest.article_url}
            target="_blank"
            rel="noopener noreferrer"
          >
            {digest.article_url}
          </a>
        </div>

        <div className="detail-drawer__tags">
          {digest.tags.map((tag) => (
            <span
              key={tag}
              className="detail-drawer__tag"
              style={{ marginRight: "0.5rem", background: "#eef", padding: "2px 8px", borderRadius: "12px" }}
            >
              {tag}
            </span>
          ))}
        </div>
      </aside>
    </div>
  );
};
