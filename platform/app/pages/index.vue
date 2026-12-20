<script setup lang="ts">
// The public landing page: what Bolhia is and how to use it. Nuxt renders it on the server (SSR),
// so search engines get the full text and the meta tags, not an empty page waiting for JavaScript.
definePageMeta({ layout: false })

const { loggedIn } = useUserSession()
const { siteUrl, widgetUrl } = useRuntimeConfig().public
const pageUrl = `${siteUrl}/` // the same address as in the sitemap

const title = 'Bolhia · AI chat agents that answer from your docs'
// Under ~155 characters: longer descriptions get cut in search results.
const description =
  'Create an AI agent from your docs and add a chat bubble to your website with one line of code. It answers visitors and saves leads when it can\'t help.'

// Search results and link previews (WhatsApp, Slack, X...) read these tags.
useSeoMeta({
  title,
  description,
  ogTitle: title,
  ogDescription: description,
  ogType: 'website',
  ogUrl: pageUrl,
  ogSiteName: 'Bolhia',
  twitterCard: 'summary'
})
useHead({
  link: [{ rel: 'canonical', href: pageUrl }],
  // Structured data: tells search engines, in their own vocabulary, that this is a web app.
  script: [{
    type: 'application/ld+json',
    innerHTML: JSON.stringify({
      '@context': 'https://schema.org',
      '@type': 'SoftwareApplication',
      'name': 'Bolhia',
      'url': pageUrl,
      'description': description,
      'applicationCategory': 'BusinessApplication',
      'operatingSystem': 'Web'
    })
  }]
})

const start = computed(() =>
  loggedIn.value
    ? { label: 'Go to dashboard', to: '/agents' }
    : { label: 'Get started', to: '/login' }
)

// The script owners get on the agent's page, with a made-up agent ID.
const snippet = buildEmbedSnippet('agt_3f9c2a71b8e04d65', widgetUrl)
const instructions = 'Be friendly and brief. When you don\'t know, offer to have the team follow up.'
const documentation = `# Opening hours
- Monday to Saturday: 6 am to 7 pm
- Sunday: 7 am to noon

# Gluten-free
We bake a gluten-free loaf every Tuesday and Friday.`

const features = [
  {
    icon: 'i-lucide-book-open-check',
    title: 'Answers from your docs',
    description: 'It finds the right part of your documentation for each question, and doesn\'t make things up.'
  },
  {
    icon: 'i-lucide-inbox',
    title: 'Never loses a customer',
    description: 'When it can\'t help, it asks for the visitor\'s email or phone and saves it in Leads for your team.'
  },
  {
    icon: 'i-lucide-message-circle',
    title: 'Test it before you install it',
    description: 'Chat with your agent in the Playground right after creating it.'
  },
  {
    icon: 'i-lucide-shield-check',
    title: 'You stay in control',
    description: 'Choose the sites it runs on, limit messages and monthly usage, and pause it at any time.'
  }
]
</script>

<template>
  <div class="min-h-screen flex flex-col">
    <header class="border-b border-default">
      <UContainer class="h-14 flex items-center justify-between">
        <NuxtLink to="/" class="flex items-center gap-2 font-semibold" aria-label="Bolhia home">
          <UIcon name="i-bolhia-logo" class="size-5 text-primary" />
          <AppName />
        </NuxtLink>
        <div class="flex items-center gap-1">
          <UColorModeButton />
          <UButton v-if="loggedIn" to="/agents" color="neutral" variant="ghost" label="Dashboard" />
          <UButton v-else to="/login" color="neutral" variant="ghost" label="Sign in" />
        </div>
      </UContainer>
    </header>

    <main class="flex-1">
      <UPageHero
        orientation="horizontal"
        :ui="{
          container: 'py-12 sm:py-16 lg:py-20 gap-10 sm:gap-y-12',
          title: 'text-4xl sm:text-5xl lg:text-6xl text-pretty tracking-tight font-bold text-highlighted'
        }"
        headline="AI chat for your website"
        title="Your docs, answering your customers"
        description="Create an AI agent, paste your documentation, and add a chat bubble to your site with one line of code."
        :links="[
          { ...start, size: 'xl', trailingIcon: 'i-lucide-arrow-right' },
          { label: 'How it works', to: '#how-it-works', size: 'xl', color: 'neutral', variant: 'subtle' }
        ]"
      >
        <ChatDemo />
      </UPageHero>

      <UPageSection
        headline="Why Bolhia"
        title="A support agent that knows its limits"
        :features="features"
        :ui="{ container: 'py-12 sm:py-16 lg:py-20', features: 'lg:grid-cols-2 max-w-3xl mx-auto' }"
      />

      <UPageSection
        id="how-it-works"
        headline="How it works"
        title="Live on your site in three steps"
        description="No code to write and nothing to host. If you can paste text, you can set it up."
        :ui="{ container: 'py-12 sm:py-16 lg:py-20' }"
      >
        <ol class="flex flex-col gap-16 lg:gap-24">
          <LandingStep
            :number="1"
            title="Create an agent"
            description="Give it a name and a few instructions, like the tone it should use and what to do when it doesn't know an answer."
          >
            <UCard>
              <div class="flex flex-col gap-4">
                <UFormField label="Name">
                  <UInput model-value="Golden Crust Bakery" class="w-full" />
                </UFormField>
                <UFormField label="Instructions">
                  <UTextarea :model-value="instructions" :rows="2" class="w-full" :ui="{ base: 'resize-none' }" />
                </UFormField>
              </div>
            </UCard>
          </LandingStep>

          <LandingStep
            :number="2"
            title="Paste your docs"
            description="FAQs, policies, prices, opening hours. The agent answers only from them, and you can update them any time."
            reverse
          >
            <UCard>
              <UFormField label="Documentation">
                <UTextarea :model-value="documentation" :rows="7" class="w-full" :ui="{ base: 'font-mono text-xs resize-none' }" />
              </UFormField>
            </UCard>
          </LandingStep>

          <LandingStep
            :number="3"
            title="Add one line to your site"
            description="Copy the script from your agent's page and paste it before </body>. The chat bubble shows up on the sites you allow."
          >
            <UCard>
              <template #header>
                <p class="font-medium">Install on your site</p>
                <p class="text-sm text-muted">Paste this script into your site's HTML, right before the closing &lt;/body&gt; tag.</p>
              </template>
              <div class="flex items-start gap-3">
                <code class="flex-1 rounded-md bg-elevated p-3 text-sm break-all">{{ snippet }}</code>
                <UButton icon="i-lucide-copy" color="neutral" variant="outline" aria-label="Copy script" />
              </div>
            </UCard>
          </LandingStep>
        </ol>
      </UPageSection>
    </main>

  </div>
</template>
