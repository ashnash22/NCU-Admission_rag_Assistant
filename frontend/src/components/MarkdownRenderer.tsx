import React from 'react';

interface MarkdownRendererProps {
  content: string;
}

export const MarkdownRenderer: React.FC<MarkdownRendererProps> = ({ content }) => {
  if (!content) return null;

  // Split into lines to parse block-level structures
  const lines = content.split('\n');
  const elements: React.ReactNode[] = [];

  let i = 0;
  while (i < lines.length) {
    const line = lines[i];

    // 1. Table Detection (Line starting with | and next line has |---)
    if (line.trim().startsWith('|') && i + 1 < lines.length && lines[i + 1].includes('|-')) {
      const tableLines: string[] = [];
      while (i < lines.length && lines[i].trim().startsWith('|')) {
        tableLines.push(lines[i]);
        i++;
      }

      // Parse table headers and rows
      const headerLine = tableLines[0];
      const headers = headerLine
        .split('|')
        .slice(1, -1)
        .map((h) => h.trim());

      const bodyRows = tableLines.slice(2).map((row) =>
        row
          .split('|')
          .slice(1, -1)
          .map((cell) => cell.trim())
      );

      elements.push(
        <div
          key={`table-${i}`}
          style={{
            overflowX: 'auto',
            margin: '0.85rem 0',
            borderRadius: '6px',
            border: '1px solid var(--color-border)',
          }}
        >
          <table
            style={{
              width: '100%',
              borderCollapse: 'collapse',
              fontSize: '0.875rem',
              textAlign: 'left',
            }}
          >
            <thead>
              <tr style={{ backgroundColor: '#f1f5f9', borderBottom: '2px solid var(--color-border)' }}>
                {headers.map((h, idx) => (
                  <th key={idx} style={{ padding: '8px 12px', fontWeight: 600 }}>
                    {formatInline(h)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {bodyRows.map((row, rIdx) => (
                <tr
                  key={rIdx}
                  style={{
                    borderBottom: '1px solid var(--color-border)',
                    backgroundColor: rIdx % 2 === 0 ? '#ffffff' : '#fafafa',
                  }}
                >
                  {row.map((cell, cIdx) => (
                    <td key={cIdx} style={{ padding: '8px 12px' }}>
                      {formatInline(cell)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
      continue;
    }

    // 2. Headings
    if (line.startsWith('### ')) {
      elements.push(
        <h4
          key={`h4-${i}`}
          style={{
            fontSize: '1rem',
            fontWeight: 700,
            margin: '0.9rem 0 0.35rem 0',
            color: 'var(--color-primary-dark, #0f172a)',
          }}
        >
          {formatInline(line.replace('### ', ''))}
        </h4>
      );
      i++;
      continue;
    }
    if (line.startsWith('## ')) {
      elements.push(
        <h3
          key={`h3-${i}`}
          style={{
            fontSize: '1.1rem',
            fontWeight: 700,
            margin: '1.1rem 0 0.45rem 0',
            color: 'var(--color-primary, #1e293b)',
          }}
        >
          {formatInline(line.replace('## ', ''))}
        </h3>
      );
      i++;
      continue;
    }
    if (line.startsWith('# ')) {
      elements.push(
        <h2
          key={`h2-${i}`}
          style={{
            fontSize: '1.25rem',
            fontWeight: 800,
            margin: '1.25rem 0 0.5rem 0',
            color: 'var(--color-primary-dark, #0f172a)',
          }}
        >
          {formatInline(line.replace('# ', ''))}
        </h2>
      );
      i++;
      continue;
    }

    // 3. Bullet lists
    if (line.trim().startsWith('- ') || line.trim().startsWith('* ')) {
      const listItems: string[] = [];
      while (i < lines.length && (lines[i].trim().startsWith('- ') || lines[i].trim().startsWith('* '))) {
        listItems.push(lines[i].trim().substring(2));
        i++;
      }
      elements.push(
        <ul
          key={`ul-${i}`}
          style={{
            margin: '0.45rem 0',
            paddingLeft: '1.35rem',
            lineHeight: 1.6,
          }}
        >
          {listItems.map((item, idx) => (
            <li key={idx} style={{ marginBottom: '0.25rem' }}>
              {formatInline(item)}
            </li>
          ))}
        </ul>
      );
      continue;
    }

    // 4. Numbered lists
    if (/^\d+\.\s/.test(line.trim())) {
      const listItems: string[] = [];
      while (i < lines.length && /^\d+\.\s/.test(lines[i].trim())) {
        listItems.push(lines[i].trim().replace(/^\d+\.\s/, ''));
        i++;
      }
      elements.push(
        <ol
          key={`ol-${i}`}
          style={{
            margin: '0.45rem 0',
            paddingLeft: '1.35rem',
            lineHeight: 1.6,
          }}
        >
          {listItems.map((item, idx) => (
            <li key={idx} style={{ marginBottom: '0.25rem' }}>
              {formatInline(item)}
            </li>
          ))}
        </ol>
      );
      continue;
    }

    // 5. Blank line
    if (!line.trim()) {
      elements.push(<div key={`sp-${i}`} style={{ height: '0.4rem' }} />);
      i++;
      continue;
    }

    // 6. Standard paragraph
    elements.push(
      <p
        key={`p-${i}`}
        style={{
          margin: '0.35rem 0',
          lineHeight: 1.65,
          color: 'inherit',
        }}
      >
        {formatInline(line)}
      </p>
    );
    i++;
  }

  return (
    <div
      style={{
        wordBreak: 'break-word',
        maxWidth: '100%',
        maxHeight: 'none',
      }}
    >
      {elements}
    </div>
  );
};

// Helper to format inline bold, code, and links
function formatInline(text: string): React.ReactNode[] {
  const parts: React.ReactNode[] = [];
  // Tokenize bold **text** and inline `code`
  const regex = /(\*\*.*?\*\*|`.*?`)/g;
  const segments = text.split(regex);

  segments.forEach((seg, idx) => {
    if (!seg) return;
    if (seg.startsWith('**') && seg.endsWith('**') && seg.length >= 4) {
      parts.push(
        <strong key={idx} style={{ fontWeight: 600 }}>
          {seg.slice(2, -2)}
        </strong>
      );
    } else if (seg.startsWith('`') && seg.endsWith('`') && seg.length >= 2) {
      parts.push(
        <code
          key={idx}
          style={{
            backgroundColor: 'rgba(0,0,0,0.06)',
            padding: '1px 5px',
            borderRadius: '4px',
            fontFamily: 'monospace',
            fontSize: '0.85em',
          }}
        >
          {seg.slice(1, -1)}
        </code>
      );
    } else {
      parts.push(seg);
    }
  });

  return parts;
}
