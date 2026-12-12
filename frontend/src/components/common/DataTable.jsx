export function DataTable({
  columns,
  data,
  emptyMessage = 'No records available.',
  onRowClick,
  variant = 'dark',
}) {
  const isLight = variant === 'light';

  if (!data || data.length === 0) {
    return (
      <div
        className={`rounded-xl border border-dashed px-6 py-10 text-center text-sm ${
          isLight ? 'border-slate-200 bg-[#F8FAFC] text-slate-500' : 'border-slate-800 text-slate-400'
        }`}
      >
        {emptyMessage}
      </div>
    );
  }

  return (
    <div
      className={`overflow-x-auto rounded-xl border ${
        isLight ? 'border-slate-200' : 'border-slate-800'
      }`}
    >
      <table
        className={`min-w-full divide-y text-left text-sm ${
          isLight ? 'divide-slate-200' : 'divide-slate-800'
        }`}
      >
        <thead
          className={`text-xs uppercase tracking-wider ${
            isLight ? 'bg-[#F8FAFC] text-slate-500' : 'bg-slate-950/70 text-slate-400'
          }`}
        >
          <tr>
            {columns.map((column) => (
              <th key={column.key} className="px-4 py-3 font-semibold">
                {column.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody
          className={`divide-y ${
            isLight ? 'divide-slate-100 bg-white' : 'divide-slate-800/70 bg-slate-900/40'
          }`}
        >
          {data.map((row, rowIndex) => (
            <tr
              key={row.id || row.analysis_id || rowIndex}
              onClick={onRowClick ? () => onRowClick(row) : undefined}
              className={
                onRowClick
                  ? `cursor-pointer transition-colors ${isLight ? 'hover:bg-emerald-50/50' : 'hover:bg-slate-800/60'}`
                  : `transition-colors ${isLight ? 'hover:bg-slate-50' : 'hover:bg-slate-900/80'}`
              }
            >
              {columns.map((column) => (
                <td
                  key={column.key}
                  className={`whitespace-nowrap px-4 py-3 ${
                    isLight ? 'text-[#1F2937]' : 'text-slate-200'
                  }`}
                >
                  {column.render ? column.render(row) : row[column.key]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
