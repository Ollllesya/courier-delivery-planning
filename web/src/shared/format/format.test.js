import { afterEach, describe, expect, it, vi } from 'vitest';
import { fileNameFromDisposition } from '@/services/live/plansApi';
import { addDaysIso, todayIso } from './date';
import { formatDuration } from './time';

afterEach(() => vi.useRealTimers());

describe('todayIso', () => {
  it('рахує «сьогодні» за київським часом, а не за UTC', () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date('2026-11-14T22:30:00Z'));
    expect(todayIso()).toBe('2026-11-15');
    vi.setSystemTime(new Date('2026-07-01T21:30:00Z'));
    expect(todayIso()).toBe('2026-07-02');
  });
});

describe('addDaysIso', () => {
  it('переходить через межу місяця і року', () => {
    expect(addDaysIso('2026-11-30', 1)).toBe('2026-12-01');
    expect(addDaysIso('2026-12-31', 1)).toBe('2027-01-01');
    expect(addDaysIso('2026-03-01', -1)).toBe('2026-02-28');
  });
});

describe('formatDuration', () => {
  it.each([
    [4120, '68 год 40 хв'],
    [60, '1 год'],
    [45, '45 хв'],
  ])('%s хв → %s', (minutes, text) => expect(formatDuration(minutes)).toBe(text));
});

describe('fileNameFromDisposition', () => {
  it('читає назву файлу із заголовка', () => {
    expect(fileNameFromDisposition('attachment; filename="plan-2026-11-14.xlsx"')).toBe(
      'plan-2026-11-14.xlsx',
    );
    expect(fileNameFromDisposition(null)).toBeNull();
  });
});
