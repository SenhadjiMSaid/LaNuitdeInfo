import { describe, expect, it } from 'vitest';
import { journeyAt, JOURNEY_DURATION } from '@/components/time-passage/journey';
describe('Time-travel sequence', () => {
  it('progresses from reveal through entry and distortion to arrival', () => {
    expect([0, 12, 25, 35].map(t => journeyAt(t).phase)).toEqual([0, 1, 2, 3]);
  });
  it('accelerates forward and finishes in golden light', () => {
    expect(journeyAt(30).travel - journeyAt(20).travel).toBeGreaterThan(journeyAt(20).travel - journeyAt(10).travel);
    expect(journeyAt(JOURNEY_DURATION)).toMatchObject({ light: 1, complete: true });
  });
  it('removes camera movement and the light wash for reduced motion', () => {
    expect(journeyAt(25, true).travel).toBe(0);
    expect(journeyAt(38, true).light).toBe(0);
  });
});
