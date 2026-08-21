export default function SummarizeButton({ onClick, loading, disabled }) {
  return (
    <button
      type="button"
      className="summarize-btn"
      onClick={onClick}
      disabled={disabled || loading}
      aria-busy={loading}
    >
      {loading ? (
        <>
          <span className="btn-spinner" aria-hidden="true" />
          Analyzing...
        </>
      ) : (
        <>✦ Summarize Conversation</>
      )}
    </button>
  );
}
