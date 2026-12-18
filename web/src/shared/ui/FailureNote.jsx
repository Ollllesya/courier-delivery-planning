import { useState } from 'react';
import { uk } from '@/shared/i18n/uk';
import styles from './FailureNote.module.css';

const LONG_COMMENT_LENGTH = 70;

export function FailureNote({ reason, comment }) {
  const [isExpanded, setIsExpanded] = useState(false);
  const isLong = Boolean(comment) && comment.length > LONG_COMMENT_LENGTH;
  return (
    <span className={styles.note}>
      {reason ? <span className={styles.reason}>{reason}</span> : null}
      {comment ? (
        <span className={`${styles.comment} ${isLong && !isExpanded ? styles.clamped : ''}`}>
          {comment}
        </span>
      ) : null}
      {isLong ? (
        <button
          type="button"
          className={styles.more}
          aria-expanded={isExpanded}
          onClick={() => setIsExpanded((value) => !value)}
        >
          {isExpanded ? uk.parcels.hideComment : uk.parcels.showComment}
        </button>
      ) : null}
    </span>
  );
}
