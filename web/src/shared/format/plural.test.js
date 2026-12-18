import { pluralCategory, pluralize } from './plural';

const FORMS = ['рейс', 'рейси', 'рейсів'];

describe('pluralize', () => {
  it('вибирає правильну форму', () => {
    expect(pluralize(1, FORMS)).toBe('1 рейс');
    expect(pluralize(2, FORMS)).toBe('2 рейси');
    expect(pluralize(5, FORMS)).toBe('5 рейсів');
    expect(pluralize(11, FORMS)).toBe('11 рейсів');
    expect(pluralize(21, FORMS)).toBe('21 рейс');
    expect(pluralize(24, FORMS)).toBe('24 рейси');
    expect(pluralize(0, FORMS)).toBe('0 рейсів');
  });
  it('повертає категорію', () => {
    expect(pluralCategory(1)).toBe('one');
    expect(pluralCategory(12)).toBe('many');
  });
});
