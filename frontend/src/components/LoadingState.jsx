import { useEffect, useState } from "react";

const MESSAGES = ["Analyzing conversation...", "Extracting key insights..."];

export default function LoadingState() {
  const [messageIndex, setMessageIndex] = useState(0);

  useEffect(() => {
    const interval = setInterval(() => {
      setMessageIndex((i) => (i + 1) % MESSAGES.length);
    }, 1800);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="state-card loading-state" role="status" aria-live="polite">
      <div className="loading-orb">
        <span className="loading-orb-inner" />
      </div>
      <p className="loading-text">{MESSAGES[messageIndex]}</p>
      <div className="skeleton-lines">
        <span className="skeleton-line skeleton-line--wide" />
        <span className="skeleton-line skeleton-line--medium" />
        <span className="skeleton-line skeleton-line--short" />
      </div>
    </div>
  );
}
