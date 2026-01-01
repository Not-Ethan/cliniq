import React from "react";
import { DigestItem } from "../hooks/useDigests";

interface DigestCardProps {
  digest: DigestItem;
  onClick: (digest: DigestItem) => void;
}

function getConfidenceColor(confidence: number): string {
  if (confidence >= 0.8) return "green";
  if (confidence >= 0.6) return "yellow";
  return "red";
}

export const DigestCard: React.FC<DigestCardProps> = ({ digest, onClick }) => {
  const truncatedSummary =
    digest.summary.length > 120
      ? digest.summary.slice(0, 120) + "..."
      : digest.summary;

  const confidenceColor = getConfidenceColor(digest.confidence);
  const confidencePct = Math.round(digest.confidence * 100);

  return (
    <div
      className="digest-card"
      onClick={() => onClick(digest)}
      style={{ cursor: "pointer", border: "1px solid #ddd", padding: "1rem", borderRadius: "8px" }}
    >
      <h3 className="digest-card__title">
        {digest.article_title ? (
          <a href={digest.article_url} onClick={(e) => e.stopPropagation()} target="_blank" rel="noopener noreferrer">
            {digest.article_title}
          </a>
        ) : (
          <a href={digest.article_url} onClick={(e) => e.stopPropagation()} target="_blank" rel="noopener noreferrer">
            {digest.article_url}
          </a>
        )}
      </h3>
      <p className="digest-card__summary">{truncatedSummary}</p>
      <div
        className="digest-card__confidence"
        data-confidence-color={confidenceColor}
        style={{ color: confidenceColor }}
      >
        Confidence: {confidencePct}%
      </div>
      <div className="digest-card__tags">
        {digest.tags.map((tag) => (
          <span key={tag} className="digest-card__tag" style={{ marginRight: "0.5rem", background: "#eee", padding: "2px 6px", borderRadius: "4px" }}>
            {tag}
          </span>
        ))}
      </div>
    </div>
  );
};
