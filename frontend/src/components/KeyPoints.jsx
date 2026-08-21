export default function KeyPoints({ points }) {
  if (!points || points.length === 0) return null;

  return (
    <section className="result-section" aria-labelledby="key-points-heading">
      <h3 id="key-points-heading" className="result-section-label">
        Key Points
      </h3>
      <ul className="key-points-list">
        {points.map((point, i) => (
          <li key={i} className="key-point-item">
            <span className="key-point-dot" aria-hidden="true" />
            {point}
          </li>
        ))}
      </ul>
    </section>
  );
}
