/**
 * The eight scoring dimensions of the Rhetora Communication Index. These are
 * fixed by the scoring engine (8 x 150 = 1200); skills and modules are not.
 */
export const DIMENSION_LABELS: Record<string, string> = {
  fluency: 'Fluency',
  pronunciation: 'Pronunciation',
  grammar: 'Grammar',
  vocabulary: 'Vocabulary',
  comprehension: 'Comprehension',
  writing: 'Writing',
  thoroughness: 'Thoroughness',
  attention: 'Attention',
};

export const DIMENSION_ORDER = Object.keys(DIMENSION_LABELS);
