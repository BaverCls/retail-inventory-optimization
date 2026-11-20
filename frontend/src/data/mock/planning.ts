// Saved candidate values and selections. These are authored results.
type Candidate = [
  productId: string,
  contribution: number,
  requiredCapacity: number,
  selected: boolean,
];

export const assortmentCandidates: Candidate[] = [
  ["P-014", 3120, 36, true],
  ["P-082", 2405, 26, true],
  ["P-105", 1782, 24, true],
  ["P-033", 360, 14, true],
  ["P-091", 1474, 22, true],
  ["P-167", 1650, 28, true],
  ["P-204", 350, 19, true],
  ["P-009", 350, 16, true],
  ["P-188", 180, 15, false],
  ["P-219", 476, 20, true],
  ["P-025", 380, 15, true],
  ["P-051", 495, 16, true],
  ["P-062", 297, 16, true],
  ["P-073", 392, 20, true],
  ["P-112", 280, 15, true],
  ["P-123", 429, 16, true],
  ["P-134", 190, 16, false],
  ["P-145", 286, 16, true],
  ["P-156", 160, 15, false],
  ["P-178", 187, 16, false],
  ["P-190", 132, 12, false],
  ["P-201", 130, 14, false],
  ["P-212", 308, 21, true],
  ["P-230", 108, 14, false],
  ["P-241", 187, 17, true],
  ["P-044", 150, 16, false],
];

export const assortmentBenchmark = {
  capacityLimit: 360,
  greedy: { objective: 14342, capacityUsed: 340, runtime: "1.2 ms" },
  dynamicProgramming: { runtime: "4.8 ms" },
};
