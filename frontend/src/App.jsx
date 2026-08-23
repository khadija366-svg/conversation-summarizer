import { useCallback, useRef, useState } from "react";

import Header from "./components/Header.jsx";
import ConversationInput, {
  MIN_TRANSCRIPT_LENGTH,
  MAX_TRANSCRIPT_LENGTH,
} from "./components/ConversationInput.jsx";
import SummarizeButton from "./components/SummarizeButton.jsx";
import EmptyState from "./components/EmptyState.jsx";
import LoadingState from "./components/LoadingState.jsx";
import ErrorMessage from "./components/ErrorMessage.jsx";
import SummaryResult from "./components/SummaryResult.jsx";
import AskQuestion from "./components/AskQuestion.jsx";
import { summarizeConversation, SummarizeApiError } from "./services/api.js";

export default function App() {
  const [transcript, setTranscript] = useState("");
  const [status, setStatus] = useState("idle"); // idle | loading | success | error
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [validationMessage, setValidationMessage] = useState(null);

  // Guards against a double-submit (e.g. rapid Enter + click) firing two requests.
  const requestInFlight = useRef(false);

  const runSummarize = useCallback(async () => {
    const trimmed = transcript.trim();

    if (!trimmed) {
      setValidationMessage("Please enter a valid conversation.");
      return;
    }
    if (trimmed.length < MIN_TRANSCRIPT_LENGTH) {
      setValidationMessage(
        `Please enter a longer conversation (at least ${MIN_TRANSCRIPT_LENGTH} characters).`
      );
      return;
    }
    if (trimmed.length > MAX_TRANSCRIPT_LENGTH) {
      setValidationMessage(
        `Conversation is too long. Please keep it under ${MAX_TRANSCRIPT_LENGTH.toLocaleString()} characters.`
      );
      return;
    }
    if (requestInFlight.current) return;

    setValidationMessage(null);
    setError(null);
    setStatus("loading");
    requestInFlight.current = true;

    try {
      const data = await summarizeConversation(trimmed);
      setResult(data);
      setStatus("success");
    } catch (err) {
      const message =
        err instanceof SummarizeApiError
          ? err.message
          : "Something went wrong while analyzing the conversation. Please try again.";
      const retryable = err instanceof SummarizeApiError ? err.retryable : true;
      setError({ message, retryable });
      setStatus("error");
    } finally {
      requestInFlight.current = false;
    }
  }, [transcript]);

  function handleTranscriptChange(value) {
    setTranscript(value);
    if (validationMessage) setValidationMessage(null);
  }

  const trimmedLength = transcript.trim().length;
  const isUnderMin = trimmedLength > 0 && trimmedLength < MIN_TRANSCRIPT_LENGTH;
  const isOverLimit = transcript.length > MAX_TRANSCRIPT_LENGTH;

  return (
    <div className="page">
      <div className="background-glow background-glow--pink" aria-hidden="true" />
      <div className="background-glow background-glow--lavender" aria-hidden="true" />

      <main className="page-content">
        <Header />

        <section className="input-card" aria-label="Conversation input">
          <ConversationInput
            value={transcript}
            onChange={handleTranscriptChange}
            disabled={status === "loading"}
          />

          {validationMessage && (
            <p className="validation-message" role="alert">
              {validationMessage}
            </p>
          )}

          <div className="input-card-actions">
            <SummarizeButton
              onClick={runSummarize}
              loading={status === "loading"}
              disabled={!transcript.trim() || isOverLimit || isUnderMin}
            />
          </div>
        </section>

        <section className="results-area" aria-live="polite">
          {status === "idle" && <EmptyState />}
          {status === "loading" && <LoadingState />}
          {status === "error" && (
            <ErrorMessage
              message={error.message}
              retryable={error.retryable}
              onRetry={runSummarize}
            />
          )}
          {status === "success" && result && (
            <>
              <SummaryResult result={result} />
              <AskQuestion transcript={transcript} disabled={status !== "success"} />
            </>
          )}
        </section>
      </main>
    </div>
  );
}
