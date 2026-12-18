import { useSearchParams } from 'react-router-dom';
import { todayIso } from '@/shared/format/date';

const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;

export function useSelectedDate() {
  const [searchParams, setSearchParams] = useSearchParams();
  const fromUrl = searchParams.get('date');
  const today = todayIso();
  const date = fromUrl && ISO_DATE.test(fromUrl) ? fromUrl : today;

  const setDate = (next) => {
    if (!ISO_DATE.test(next)) return;
    setSearchParams((params) => {
      const updated = new URLSearchParams(params);
      updated.set('date', next);
      return updated;
    });
  };
  return { date, setDate, today, isToday: date === today, isPast: date < today };
}
