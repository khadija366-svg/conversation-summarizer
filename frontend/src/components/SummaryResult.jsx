import AnalysisCards from "./AnalysisCards.jsx";
import KeyPoints from "./KeyPoints.jsx";
import TopicTags from "./TopicTags.jsx";

export default function SummaryResult({ result }) {
  return (
    <div className="result-card" aria-live="polite">
      <section className="result-section">
        <h3 className="result-section-label">AI Summary</h3>
        <p className="result-summary-text">{result.summary}</p>
      </section>

      <KeyPoints points={result.key_points} />

      <section className="result-section">
        <h3 className="result-section-label">Customer Request</h3>
        <p className="result-customer-request">{result.customer_request}</p>
      </section>

      <AnalysisCards
        sentiment={result.sentiment}
        resolutionStatus={result.resolution_status}
        followUpRequired={result.follow_up_required}
      />

      <TopicTags tags={result.topic_tags} />
    </div>
  );
}
