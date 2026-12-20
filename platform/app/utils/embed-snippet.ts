/**
 * Builds the HTML snippet the agent owner pastes into their site.
 * It only carries the agent's public ID: never a secret key.
 */
export function buildEmbedSnippet(publicId: string, widgetBaseUrl: string): string {
  const src = new URL('/widget.js', widgetBaseUrl).toString()
  return `<script src="${src}" data-agent-id="${publicId}" async></script>`
}
