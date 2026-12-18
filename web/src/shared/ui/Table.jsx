import { Icon } from './icons/Icon';
import styles from './Table.module.css';

export function Table({
  caption,
  columns,
  rows,
  getRowKey,
  sort,
  onSortChange,
  getRowClassName,
  onRowClick,
}) {
  return (
    <div className={styles.scroll}>
      <table className={styles.table}>
        <caption className="visually-hidden">{caption}</caption>
        <thead>
          <tr>
            {columns.map((column) => {
              const isSorted = sort?.key === column.key;
              return (
                <th
                  key={column.key}
                  scope="col"
                  className={column.numeric ? styles.numeric : undefined}
                  style={column.width ? { width: column.width } : undefined}
                  aria-sort={
                    isSorted ? (sort.direction === 'asc' ? 'ascending' : 'descending') : undefined
                  }
                >
                  {column.sortable ? (
                    <button
                      type="button"
                      className={styles.sortButton}
                      onClick={() => onSortChange(column.key)}
                    >
                      {column.header}
                      {isSorted ? (
                        <Icon
                          name={sort.direction === 'asc' ? 'chevronUp' : 'chevronDown'}
                          size={12}
                        />
                      ) : null}
                    </button>
                  ) : (
                    column.header
                  )}
                </th>
              );
            })}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr
              key={getRowKey(row)}
              className={getRowClassName?.(row)}
              onClick={onRowClick ? () => onRowClick(row) : undefined}
            >
              {columns.map((column) => (
                <td
                  key={column.key}
                  className={
                    [column.numeric ? styles.numeric : '', column.wrap ? styles.wrap : '']
                      .filter(Boolean)
                      .join(' ') || undefined
                  }
                  title={
                    !column.wrap && typeof row[column.key] === 'string'
                      ? row[column.key]
                      : undefined
                  }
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
