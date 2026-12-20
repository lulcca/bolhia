const PREFIX = 'agt_'

/** The agent's public ID, e.g. agt_3f9a1c2b7d4e8f60. It goes in the script customers paste into their site. */
export function generatePublicId(): string {
  return PREFIX + crypto.randomUUID().replaceAll('-', '').slice(0, 16)
}
