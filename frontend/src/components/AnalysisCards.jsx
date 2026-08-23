const SENTIMENT_LABELS = {
  positive: "Positive",
  neutral: "Neutral",
  negative: "Negative",
  frustrated: "Frustrated",
};

const RESOLUTION_LABELS = {
  resolved: "Resolved",
  unresolved: "Unresolved",
  unclear: "Unclear",
};

export default function AnalysisCards({ sentiment, resolutionStatus, followUpRequired }) {
  // Each field is nullable - the AI returns null when a card genuinely
  // doesn't apply to this conversation (e.g. a plain product question has
  // no resolution to track). Render only the cards that have a real value
  // instead of showing a misleading default like "Not required" for a
  // null follow-up, or "null" as a literal sentiment label.
  const hasSentiment = sentiment !== null && sentiment !== undefined;
  const hasResolution = resolutionStatus !== null && resolutionStatus !== undefined;
  const hasFollowUp = followUpRequired !== null && followUpRequired !== undefined;

  if (!hasSentiment && !hasResolution && !hasFollowUp) {
    return null;
  }

  return (
    <section className="analysis-cards" aria-label="Conversation analysis">
      {hasSentiment && (
        <div className={`analysis-card sentiment-${sentiment}`}>
          <span className="analysis-card-label">Sentiment</span>
          <span className="analysis-card-value">
            {SENTIMENT_LABELS[sentiment] || sentiment}
          </span>
        </div>
      )}

      {hasResolution && (
        <div className={`analysis-card resolution-${resolutionStatus}`}>
          <span className="analysis-card-label">Resolution</span>
          <span className="analysis-card-value">
            {RESOLUTION_LABELS[resolutionStatus] || resolutionStatus}
          </span>
        </div>
      )}

      {hasFollowUp && (
        <div className={`analysis-card follow-up-${followUpRequired}`}>
          <span className="analysis-card-label">Follow-up</span>
          <span className="analysis-card-value">
            {followUpRequired ? "Required" : "Not required"}
          </span>
        </div>
      )}
    </section>
  );
}
