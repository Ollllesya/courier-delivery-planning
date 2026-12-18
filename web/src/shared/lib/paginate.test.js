import { paginate } from './paginate';

const items = Array.from({ length: 45 }, (_, i) => i);

describe('paginate', () => {
  it('віддає першу сторінку', () => {
    const result = paginate(items, 1, 20);
    expect(result).toMatchObject({ page: 1, pageCount: 3, from: 1, to: 20, total: 45 });
    expect(result.items).toHaveLength(20);
  });
  it('остання сторінка неповна', () => {
    expect(paginate(items, 3, 20)).toMatchObject({ from: 41, to: 45 });
  });
  it('обмежує номер сторінки і працює з порожнім списком', () => {
    expect(paginate(items, 99, 20).page).toBe(3);
    expect(paginate([], 1, 20)).toMatchObject({ from: 0, to: 0, pageCount: 1 });
  });
});
