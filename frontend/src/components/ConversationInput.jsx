export const MIN_TRANSCRIPT_LENGTH = 20;
export const MAX_TRANSCRIPT_LENGTH = 10000;

export default function ConversationInput({ value, onChange, disabled }) {
  const length = value.length;
  const overLimit = length > MAX_TRANSCRIPT_LENGTH;
  const underMin = length > 0 && length < MIN_TRANSCRIPT_LENGTH;

  return (
    <div className="input-block">
      <div className="input-label-row">
        <label htmlFor="transcript-input" className="input-label">
          Conversation Transcript
        </label>
        {value.length > 0 && (
          <button
            type="button"
            className="clear-btn"
            onClick={() => onChange("")}
            disabled={disabled}
          >
            Clear
          </button>
        )}
      </div>

      <textarea
        id="transcript-input"
        className={`transcript-textarea${overLimit || underMin ? " over-limit" : ""}`}
        placeholder="Paste a customer support conversation here..."
        value={value}
        onChange={(e) => onChange(e.target.value)}
        disabled={disabled}
        rows={10}
        aria-describedby="char-counter"
        aria-invalid={overLimit || underMin}
      />

      <div className="input-footer">
        <span
          id="char-counter"
          className={`char-counter${overLimit || underMin ? " over-limit" : ""}`}
        >
          {length.toLocaleString()} / {MAX_TRANSCRIPT_LENGTH.toLocaleString()} characters
        </span>
        {overLimit && (
          <span className="char-counter-warning" role="alert">
            Conversation is too long. Please keep it under{" "}
            {MAX_TRANSCRIPT_LENGTH.toLocaleString()} characters.
          </span>
        )}
        {!overLimit && underMin && (
          <span className="char-counter-warning" role="alert">
            Please enter at least {MIN_TRANSCRIPT_LENGTH} characters.
          </span>
        )}
      </div>
    </div>
  );
}