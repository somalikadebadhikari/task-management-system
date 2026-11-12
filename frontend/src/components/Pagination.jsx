export default function Pagination({ total, limit, offset, onChange }) {
  if (total === 0) return null;
  const from = offset + 1;
  const to = Math.min(offset + limit, total);
  return (
    <div className="flex items-center justify-between gap-3 border-t border-line px-4 py-3 text-sm text-muted">
      <span>Showing {from} to {to} of {total}</span>
      <div className="flex gap-2">
        <button className="btn" disabled={offset === 0} onClick={() => onChange(Math.max(0, offset - limit))}>Previous</button>
        <button className="btn" disabled={to >= total} onClick={() => onChange(offset + limit)}>Next</button>
      </div>
    </div>
  );
}
