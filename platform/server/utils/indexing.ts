import { createError } from 'nuxt/server'

/** Asks the agent service to re-chunk and re-embed an agent's documentation (RAG). */
export async function indexAgentDocumentation(agentId: string) {
  const config = useRuntimeConfig()
  try {
    // PUT = "replace this agent's chunks": the agent service rebuilds them from the saved documentation.
    const response = await $fetch<{ chunks: number }>(`/agents/${agentId}/chunks`, {
      baseURL: config.agentServiceUrl,
      method: 'PUT',
      headers: { 'X-Internal-Secret': config.internalApiSecret }
    })
    // Only the agent service answers with a chunk count. Without a base URL, $fetch would quietly call
    // a route of this same server instead (and "succeed"), so a missing count means it never got there.
    if (typeof response?.chunks !== 'number') throw new Error(`Unexpected response from the agent service`)
  } catch (error) {
    console.error('Indexing failed:', error)
    throw createError({
      status: 502,
      message: "Your changes were saved, but the documentation couldn't be indexed. Please save again."
    })
  }
}
