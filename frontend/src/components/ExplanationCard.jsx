import React from 'react';

export default function ExplanationCard({ result }) {
  if (!result) return null;
  return (
    <section className="explanation">
      <h3>Plain-language explanation</h3>
      <p>{result.explanation}</p>
      <h3>Evidence</h3>
      <p>{result.evidence}</p>
      <h3>Suggested checks</h3>
      <ul>
        {(result.recommended_checks || []).map((check) => (
          <li key={check}>{check}</li>
        ))}
      </ul>
      <h3>Possible causes</h3>
      <ul>
        {(result.possible_causes || []).map((cause) => (
          <li key={cause}>{cause}</li>
        ))}
      </ul>
      <h3>Corrective actions</h3>
      <ul>
        {(result.recommended_corrective_actions || []).map((action) => (
          <li key={action}>{action}</li>
        ))}
      </ul>
    </section>
  );
}
