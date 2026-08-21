export default function EmptyState() {
  return (
    <div className="state-card empty-state">
      <span className="empty-glyph" aria-hidden="true">
        ✦
      </span>
      <p className="empty-title">Your conversation insights will appear here.</p>
      <p className="empty-subtext">
        Paste a conversation above and let AI turn it into structured insights.
      </p>
    </div>
  );
}
