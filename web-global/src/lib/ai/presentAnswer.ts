export const BOTTOM_LINE_NOTICE =
  'I can provide facts, data, primary policy sources and verifiable calculations only, not investment advice, return guarantees or price predictions, and I do not speak for any government or official body.';

const PASSES = ['not investment advice', 'do not provide investment advice', 'does not provide investment advice'];
const BANS = ['recommend investing', 'worth investing', 'guaranteed return', 'you should buy'];

/** The server already filters the reply. This checks the text about to be shown. The notice itself is allowed through. */
export function presentAnswer(raw: string): string {
  const lower = raw.toLowerCase();
  if (PASSES.some((phrase) => lower.includes(phrase))) return raw;
  if (BANS.some((phrase) => lower.includes(phrase))) return BOTTOM_LINE_NOTICE;
  return raw;
}
