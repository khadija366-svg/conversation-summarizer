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
  return (
    <section className="analysis-cards" aria-label="Conversation analysis">
      <div className={`analysis-card sentiment-${sentiment}`}>
        <span className="analysis-card-label">Sentiment</span>
        <span className="analysis-card-value">
          {SENTIMENT_LABELS[sentiment] || sentiment}
        </span>
      </div>

      <div className={`analysis-card resolution-${resolutionStatus}`}>
        <span className="analysis-card-label">Resolution</span>
        <span className="analysis-card-value">
          {RESOLUTION_LABELS[resolutionStatus] || resolutionStatus}
        </span>
      </div>

      <div className={`analysis-card follow-up-${followUpRequired}`}>
        <span className="analysis-card-label">Follow-up</span>
        <span className="analysis-card-value">
          {followUpRequired ? "Required" : "Not required"}
        </span>
      </div>
    </section>
  );
}
