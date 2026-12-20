<script setup lang="ts">
// A looping, made-up demo for the landing page: a bakery's website with our chat bubble in the
// corner. A cursor goes to the bubble while the "camera" zooms in, the chat opens big, a question
// gets typed and answered, then it closes and the camera zooms back out. Plain HTML that copies the
// real widget's look (agent/app/widget), so it's sharp on any screen and weighs nothing. The chat
// uses the bakery's own amber, like an owner who picked their brand color for it.

type Message = { role: 'user' | 'assistant', text: string }

const GREETING: Message = { role: 'assistant', text: 'Hi! How can I help you?' }
const QUESTION = 'Do you have gluten-free bread?'
const ANSWER = 'Yes! We bake a gluten-free loaf every Tuesday and Friday. It usually sells out by noon.'

// The site is drawn at a fixed 800×600 ("stage" pixels), then scaled to fit the page. ZOOM is how
// close the camera gets: enough to fill the view with the open chat, anchored at the bottom-right.
const STAGE_WIDTH = 800
const ZOOM = 1.36
const CURSOR = {
  middle: { x: 400, y: 300 },
  bubble: { x: 756, y: 556 },
  close: { x: 760, y: 196 }
}

// Starts (and is rendered on the server) zoomed in with the whole conversation: that's also what
// people who ask their system for less motion keep seeing, since the loop never starts for them.
const zoom = ref(ZOOM)
const open = ref(true)
const pressed = ref(false)
const messages = ref<Message[]>([GREETING, { role: 'user', text: QUESTION }, { role: 'assistant', text: ANSWER }])
const draft = ref('')
const typing = ref(false)
const cursor = ref({ ...CURSOR.close, visible: false })

const viewport = ref<HTMLElement>()
const fit = ref(0.7) // stage → screen scale, measured once the page runs in the browser
const measured = ref(false)

let stopped = false
const wait = (ms: number) => new Promise(resolve => setTimeout(resolve, ms))
const moveCursor = (to: { x: number, y: number }) => (cursor.value = { ...to, visible: true })

async function play() {
  while (!stopped) {
    await wait(2500)
    if (stopped) return

    // Close the chat with its X, then zoom out to show the whole site
    moveCursor(CURSOR.close)
    await wait(900)
    open.value = false
    await wait(300)
    zoom.value = 1
    moveCursor(CURSOR.middle)
    await wait(1800)
    if (stopped) return

    // Head for the bubble while the camera zooms in, then click it
    moveCursor(CURSOR.bubble)
    zoom.value = ZOOM
    await wait(1300)
    messages.value = [GREETING]
    pressed.value = true
    await wait(160)
    pressed.value = false
    open.value = true
    cursor.value.visible = false
    await wait(900)

    // Type the question, one letter at a time, then "press Enter"
    for (const letter of QUESTION) {
      if (stopped) return
      draft.value += letter
      await wait(55)
    }
    await wait(450)
    messages.value.push({ role: 'user', text: QUESTION })
    draft.value = ''

    // The agent "thinks", then answers
    typing.value = true
    await wait(1400)
    typing.value = false
    messages.value.push({ role: 'assistant', text: ANSWER })
  }
}

let resizeObserver: ResizeObserver | undefined
onMounted(() => {
  resizeObserver = new ResizeObserver(([entry]) => {
    fit.value = entry!.contentRect.width / STAGE_WIDTH
    measured.value = true
  })
  resizeObserver.observe(viewport.value!)
  if (!window.matchMedia('(prefers-reduced-motion: reduce)').matches) play()
})
onBeforeUnmount(() => {
  stopped = true
  resizeObserver?.disconnect()
})
</script>

<template>
  <!-- Decorative: screen readers skip it (the page's text already says what it shows). -->
  <div class="w-full overflow-hidden rounded-xl bg-white text-left shadow-2xl ring-1 ring-black/10" aria-hidden="true">
    <!-- Browser window bar -->
    <div class="flex items-center gap-3 border-b border-zinc-200 bg-zinc-100 px-3 py-2">
      <div class="flex gap-1.5">
        <span class="size-2.5 rounded-full bg-zinc-300" />
        <span class="size-2.5 rounded-full bg-zinc-300" />
        <span class="size-2.5 rounded-full bg-zinc-300" />
      </div>
      <div class="flex-1 rounded-md bg-white px-3 py-0.5 text-center text-xs text-zinc-500">goldencrust.com</div>
    </div>

    <div ref="viewport" class="relative aspect-[4/3] overflow-hidden">
      <!-- The stage, scaled to fit; hidden until measured so it never shows at the wrong size -->
      <div
        class="absolute top-0 left-0 h-[600px] w-[800px] origin-top-left transition-opacity duration-300"
        :class="measured ? 'opacity-100' : 'opacity-0'"
        :style="{ transform: `scale(${fit})` }"
      >
        <!-- The camera: zooms in on the bottom-right corner, where the bubble lives -->
        <div
          class="relative size-full origin-bottom-right transition-transform duration-[1200ms] ease-in-out"
          :style="{ transform: `scale(${zoom})` }"
        >
          <!-- The bakery's website -->
          <div class="size-full bg-white text-zinc-800">
            <div class="flex h-14 items-center justify-between px-8">
              <span class="font-serif text-xl font-bold text-amber-900">Golden Crust</span>
              <div class="flex gap-6 text-sm text-zinc-500">
                <span>Menu</span><span>Order</span><span>Visit us</span>
              </div>
            </div>
            <div class="mx-8 flex items-center gap-8 rounded-2xl bg-amber-50 p-8">
              <div class="flex-1">
                <p class="font-serif text-4xl leading-tight font-bold text-amber-950">Fresh bread,<br>every morning</p>
                <p class="mt-3 text-zinc-600">Sourdough, baguettes and pastries, baked daily at 123 Main Street.</p>
                <span class="mt-5 inline-block rounded-lg bg-amber-700 px-4 py-2 text-sm font-semibold text-white">See the menu</span>
              </div>
              <div class="flex size-40 items-center justify-center rounded-2xl bg-amber-200/70">
                <UIcon name="i-lucide-wheat" class="size-20 text-amber-700" />
              </div>
            </div>
            <div class="mx-8 mt-6 grid grid-cols-3 gap-4">
              <div v-for="item in [['i-lucide-croissant', 'Croissant', '$3.50'], ['i-lucide-wheat', 'Sourdough loaf', '$8.00'], ['i-lucide-cookie', 'Cinnamon cookie', '$2.00']]" :key="item[1]" class="rounded-xl border border-zinc-200 p-4">
                <UIcon :name="item[0]!" class="size-8 text-amber-700" />
                <p class="mt-2 font-semibold">{{ item[1] }}</p>
                <p class="text-sm text-zinc-500">{{ item[2] }}</p>
              </div>
            </div>
          </div>

          <!-- Our chat, the same look as the real one -->
          <Transition
            enter-active-class="transition duration-300 ease-out"
            enter-from-class="opacity-0 translate-y-4 scale-95"
            leave-active-class="transition duration-200 ease-in"
            leave-to-class="opacity-0 translate-y-4 scale-95"
          >
            <div
              v-if="open"
              class="absolute right-4 bottom-[84px] flex h-[340px] w-[280px] origin-bottom-right flex-col overflow-hidden rounded-2xl bg-white text-sm text-zinc-900 shadow-2xl ring-1 ring-black/5"
            >
              <div class="flex items-center gap-1 bg-amber-700 py-2.5 pr-2 pl-4 text-white">
                <span class="flex-1 font-semibold">Golden Crust Bakery</span>
                <span class="flex size-7 items-center justify-center"><UIcon name="i-lucide-rotate-ccw" class="size-4" /></span>
                <span class="flex size-7 items-center justify-center"><UIcon name="i-lucide-x" class="size-[18px]" /></span>
              </div>

              <div class="flex flex-1 flex-col justify-end gap-2 overflow-hidden p-3">
                <TransitionGroup
                  enter-active-class="transition duration-300 ease-out"
                  enter-from-class="opacity-0 translate-y-2"
                >
                  <p
                    v-for="(message, index) in messages"
                    :key="index"
                    class="max-w-[85%] rounded-2xl px-3 py-2"
                    :class="message.role === 'user'
                      ? 'self-end rounded-br-sm bg-amber-700 text-white'
                      : 'self-start rounded-bl-sm bg-zinc-100'"
                  >
                    {{ message.text }}
                  </p>
                  <p v-if="typing" key="typing" class="self-start rounded-2xl rounded-bl-sm bg-zinc-100 px-3 py-2 tracking-widest text-zinc-500">
                    •••
                  </p>
                </TransitionGroup>
              </div>

              <div class="flex gap-2 border-t border-zinc-200 p-2.5">
                <div class="flex-1 rounded-[10px] border px-3 py-1.5 break-words" :class="draft ? 'border-amber-700' : 'border-zinc-300 text-zinc-400'">
                  {{ draft || 'Type your question…' }}<span v-if="draft" class="animate-pulse">|</span>
                </div>
                <span class="flex items-center rounded-[10px] bg-amber-700 px-3 font-semibold text-white">Send</span>
              </div>
            </div>
          </Transition>

          <div
            class="absolute right-4 bottom-4 flex size-14 items-center justify-center rounded-full bg-amber-700 text-white shadow-lg transition-transform duration-150"
            :class="pressed ? 'scale-90' : 'scale-100'"
          >
            <UIcon :name="open ? 'i-lucide-x' : 'i-bolhia-logo'" class="size-7" />
          </div>

          <!-- The visitor's mouse -->
          <svg
            class="absolute size-7 transition-all duration-[900ms] ease-in-out"
            :class="cursor.visible ? 'opacity-100' : 'opacity-0'"
            :style="{ left: `${cursor.x}px`, top: `${cursor.y}px` }"
            viewBox="0 0 24 24"
            fill="black"
            stroke="white"
            stroke-width="1.5"
            stroke-linejoin="round"
          >
            <path d="M4.037 4.688a.495.495 0 0 1 .651-.651l16 6.5a.5.5 0 0 1-.063.947l-6.124 1.58a2 2 0 0 0-1.438 1.435l-1.579 6.126a.5.5 0 0 1-.947.063z" />
          </svg>
        </div>
      </div>
    </div>
  </div>
</template>
