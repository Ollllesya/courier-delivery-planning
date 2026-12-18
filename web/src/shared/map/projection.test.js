import { createProjector } from './projection';

describe('createProjector', () => {
  const points = [
    { lat: 50.4, lng: 30.4 },
    { lat: 50.5, lng: 30.6 },
  ];
  const project = createProjector(points, 10);

  it('розміщує крайні точки на відступах, північ угорі', () => {
    expect(project(points[0])).toEqual({ x: 10, y: 90 });
    expect(project(points[1])).toEqual({ x: 90, y: 10 });
  });
  it('ставить єдину точку в центр', () => {
    expect(createProjector([points[0]])(points[0])).toEqual({ x: 50, y: 50 });
  });
  it('тримає проміжні точки всередині прямокутника', () => {
    const { x, y } = project({ lat: 50.45, lng: 30.5 });
    expect(x).toBeGreaterThan(10);
    expect(x).toBeLessThan(90);
    expect(y).toBeGreaterThan(10);
    expect(y).toBeLessThan(90);
  });
});
