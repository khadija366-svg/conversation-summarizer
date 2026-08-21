export default function TopicTags({ tags }) {
  if (!tags || tags.length === 0) return null;

  return (
    <section className="result-section" aria-labelledby="topics-heading">
      <h3 id="topics-heading" className="result-section-label">
        Topics
      </h3>
      <div className="topic-tags">
        {tags.map((tag, i) => (
          <span className="topic-tag" key={i}>
            {tag}
          </span>
        ))}
      </div>
    </section>
  );
}
