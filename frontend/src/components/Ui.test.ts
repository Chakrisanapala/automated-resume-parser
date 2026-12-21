import { describe, expect, it } from 'vitest';
import { formatPct } from './Ui';

describe('formatPct', () => {
  it('formats numeric percentages and handles null safely', () => {
    expect(formatPct(82.34)).toBe('82.3%');
    expect(formatPct(null)).toBe('—');
    expect(formatPct(undefined)).toBe('—');
  });
});
