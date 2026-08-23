import { useState } from "react";

import { askQuestion, SummarizeApiError } from "../services/api.js";

const MAX_QUESTION_LENGTH = 300;

export default function AskQuestion({ transcript, disabled }) {
  const [question, setQuestion] = useState("");
  const [status, setStatus] = useState("idle"); // idle | loading | success | error
  const [answer, setAnswer] = useState(null);
  const [error, setError] = useState(null);

  async function handleAsk() {
    const trimmedQuestion = question.trim();
    const trimmedTranscript = transcript.trim();

    if (!trimmedTranscript) {
      setError("Please enter a conversation transcript first.");
      setStatus("error");
      return;
    }
    if (!trimmedQuestion) {
      setError("Please enter a question about the conversation.");
      setStatus("error");
      return;
    }

    setStatus("loading");
    setError(null);
    setAnswer(null);

    try {
      const result = await askQuestion(trimmedTranscript, trimmedQuestion);
      setAnswer(result);
      setStatus("success");
    } catch (err) {
      const message =
        err instanceof SummarizeApiError
          ? err.message
          : "Something went wrong while answering your question. Please try again.";
      setError(message);
      setStatus("error");
    }
  }

  function handleKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleAsk();
    }
  }

  return (
    <section className="ask-question-card" aria-label="Ask a question about this conversation">
      <h3 className="result-section-label">Ask a Question</h3>
      <p className="ask-question-hint">
        Ask anything specific about this conversation - e.g. "What product did the customer mention?"
      </p>

      <div className="ask-question-input-row">
        <input
          type="text"
          className="ask-question-input"
          placeholder="Ask a question about this conversation..."
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={disabled || status === "loading"}
          maxLength={MAX_QUESTION_LENGTH}
          aria-label="Question about the conversation"
        />
        <button
          type="button"
          className="ask-question-btn"
          onClick={handleAsk}
          disabled={disabled || status === "loading" || !question.trim()}
        >
          {status === "loading" ? "Asking..." : "Ask"}
        </button>
      </div>

      {status === "error" && error && (
        <p className="ask-question-error" role="alert">
          {error}
        </p>
      )}

      {status === "success" && answer && (
        <div
          className={`ask-question-answer${answer.answerable ? "" : " ask-question-answer--unanswerable"}`}
          aria-live="polite"
        >
          {answer.answer}
        </div>
      )}
    </section>
  );
}
