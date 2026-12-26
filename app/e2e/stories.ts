/** The stories backend/tests/e2e/seed.py puts in the test database. Keep the two in step. */
export const STORIES = {
  farmBill: { id: 'farm-bill', headline: 'Senate passes farm bill renewing crop insurance' },
  illinoisLaw: {
    id: 'illinois-insulin',
    headline: 'Illinois HB 96: Caps insulin copays at $35 a month',
  },
  chicagoFees: {
    id: 'chicago-fees',
    headline: 'Chicago City Council caps late fees on water bills',
  },
  courtRuling: { id: 'court-ruling', headline: 'Supreme Court upholds federal wetlands rule' },
  waterBill: { id: 'water-bill', headline: 'House approves water infrastructure bill' },
  sleepStudy: { id: 'sleep-study', headline: 'How sleep clears waste from the brain' },
  marsRock: { id: 'mars-rock', headline: 'Rover finds layered rock on Mars' },
} as const;

export const CORRECTION_NOTE = 'The vote was 6-3, not 5-4.';
