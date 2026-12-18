import { useRef, useState } from 'react';
import { uk } from '@/shared/i18n/uk';
import { Icon } from './icons/Icon';
import styles from './FileDrop.module.css';

export function FileDrop({ accept, onFile }) {
  const inputRef = useRef(null);
  const [isOver, setIsOver] = useState(false);

  const handleDrop = (event) => {
    event.preventDefault();
    setIsOver(false);
    const file = event.dataTransfer.files?.[0];
    if (file) onFile(file);
  };

  return (
    <div
      className={`${styles.zone} ${isOver ? styles.over : ''}`}
      onDragOver={(event) => {
        event.preventDefault();
        setIsOver(true);
      }}
      onDragLeave={() => setIsOver(false)}
      onDrop={handleDrop}
    >
      <Icon name="upload" size={24} />
      <span>
        {uk.fileDrop.hint}{' '}
        <button type="button" className={styles.link} onClick={() => inputRef.current.click()}>
          {uk.fileDrop.choose}
        </button>
      </span>
      <input
        ref={inputRef}
        type="file"
        accept={accept}
        className="visually-hidden"
        tabIndex={-1}
        onChange={(event) => {
          const file = event.target.files?.[0];
          if (file) onFile(file);
          event.target.value = '';
        }}
      />
    </div>
  );
}
