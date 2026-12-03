import { ArrowDown, ArrowUp, ArrowUpDown, ChevronLeft, ChevronRight } from 'lucide-react';
import { useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import { EmptyState, IconButton } from '../ui/Primitives';
import { number } from '../../lib/format';

export interface Column<T> {
  key: string;
  label: string;
  render: (row: T) => ReactNode;
  sortValue?: (row: T) => string | number;
  className?: string;
}
export function DataTable<T>({
  rows,
  columns,
  getId,
  onRow,
  pageSize: initialSize = 10,
  paginated = true,
  label = 'records',
  emptyTitle,
  onReset,
  defaultSort,
}: {
  rows: T[];
  columns: Column<T>[];
  getId: (row: T) => string;
  onRow?: (row: T) => void;
  pageSize?: number;
  paginated?: boolean;
  label?: string;
  emptyTitle?: string;
  onReset?: () => void;
  defaultSort?: { key: string; direction: 'asc' | 'desc' };
}) {
  const [sort, setSort] = useState(defaultSort);
  const [page, setPage] = useState(0);
  const [pageSize, setSize] = useState(initialSize);
  const sorted = useMemo(() => {
    const column = columns.find((item) => item.key === sort?.key);
    if (!sort || !column?.sortValue) return rows;
    const compare = column.sortValue;
    return [...rows].sort((a, b) => {
      const av = compare(a),
        bv = compare(b);
      return (
        (typeof av === 'number' && typeof bv === 'number'
          ? av - bv
          : String(av).localeCompare(String(bv))) * (sort.direction === 'asc' ? 1 : -1)
      );
    });
  }, [rows, columns, sort]);
  const maxPage = Math.max(0, Math.ceil(rows.length / pageSize) - 1);
  const currentPage = Math.min(page, maxPage);
  const visible = paginated
    ? sorted.slice(currentPage * pageSize, (currentPage + 1) * pageSize)
    : sorted;
  return (
    <div className="data-table-wrapper">
      <div className="table-scroll">
        <table className="data-table">
          <caption className="sr-only">{label} table. Select a column heading to sort.</caption>
          <thead>
            <tr>
              {columns.map((column) => (
                <th
                  key={column.key}
                  className={column.className}
                  scope="col"
                  aria-sort={
                    sort?.key === column.key
                      ? sort.direction === 'asc'
                        ? 'ascending'
                        : 'descending'
                      : undefined
                  }
                >
                  {column.sortValue ? (
                    <button
                      onClick={() => {
                        setSort({
                          key: column.key,
                          direction:
                            sort?.key === column.key && sort.direction === 'desc' ? 'asc' : 'desc',
                        });
                        setPage(0);
                      }}
                    >
                      {column.label}
                      {sort?.key === column.key ? (
                        sort.direction === 'asc' ? (
                          <ArrowUp size={12} />
                        ) : (
                          <ArrowDown size={12} />
                        )
                      ) : (
                        <ArrowUpDown className="sort-icon" size={12} />
                      )}
                    </button>
                  ) : (
                    column.label
                  )}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {visible.map((row) => (
              <tr
                key={getId(row)}
                onClick={onRow ? () => onRow(row) : undefined}
                tabIndex={onRow ? 0 : undefined}
                onKeyDown={(event) => {
                  if (onRow && (event.key === 'Enter' || event.key === ' ')) {
                    event.preventDefault();
                    onRow(row);
                  }
                }}
                className={onRow ? 'clickable-row' : undefined}
                aria-label={onRow ? `Inspect ${getId(row)}` : undefined}
              >
                {columns.map((column) => (
                  <td key={column.key} className={column.className}>
                    {column.render(row)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {rows.length === 0 && <EmptyState title={emptyTitle} onReset={onReset} />}
      {paginated && rows.length > 0 && (
        <div className="table-footer">
          <span aria-live="polite">
            Showing{' '}
            <strong>
              {number(currentPage * pageSize + 1)}–
              {number(Math.min((currentPage + 1) * pageSize, rows.length))}
            </strong>{' '}
            of <strong>{number(rows.length)}</strong> {label}
          </span>
          <div className="pagination">
            <label>
              <span className="sr-only">Rows per page</span>
              <select
                value={pageSize}
                onChange={(event) => {
                  setSize(Number(event.target.value));
                  setPage(0);
                }}
              >
                {[10, 20, 50].map((size) => (
                  <option key={size} value={size}>
                    {size} / page
                  </option>
                ))}
              </select>
            </label>
            <span className="pagination-page">
              {currentPage + 1} / {maxPage + 1}
            </span>
            <IconButton
              label="Previous page"
              disabled={currentPage === 0}
              onClick={() => setPage(currentPage - 1)}
            >
              <ChevronLeft size={16} />
            </IconButton>
            <IconButton
              label="Next page"
              disabled={currentPage === maxPage}
              onClick={() => setPage(currentPage + 1)}
            >
              <ChevronRight size={16} />
            </IconButton>
          </div>
        </div>
      )}
    </div>
  );
}
