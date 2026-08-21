export default function ErrorMessage({ message, onRetry, retryable }) {
  return (
    <div className="state-card error-state" role="alert" aria-live="assertive">
      <span className="error-glyph" aria-hidden="true">
        !
      </span>
      <p className="error-text">{message}</p>
      {retryable && onRetry && (
        <button type="button" className="retry-btn" onClick={onRetry}>
          Try again
        </button>
      )}
    </div>
  );
}
