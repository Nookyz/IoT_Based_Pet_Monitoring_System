interface Props {
  summary: string;
  waitingFor: string[];
}

// Marks a section whose Backend or AI part does not exist yet. Remove it when the feature is built.
export function NotImplemented({ summary, waitingFor }: Props) {
  return (
    <section className="soon">
      <h2>Not available yet</h2>
      <p>{summary}</p>
      <h3>Waiting for</h3>
      <ul>
        {waitingFor.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </section>
  );
}
