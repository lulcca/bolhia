// BolhIA loader: the script an agent owner pastes into their site.
//   <script src="https://<agent service>/widget.js" data-agent-id="agt_..." async></script>
// It only draws the bubble. The chat itself is a page of ours inside an iframe, so the owner's CSS
// and JavaScript can't touch it, and the browser only shows it on the agent's allowed domains.
;(() => {
  const script = document.currentScript
  const agentId = script?.dataset.agentId
  if (!agentId) {
    console.warn('BolhIA: add data-agent-id to the script tag')
    return
  }
  // The frame lives where this script came from: the agent service.
  const serviceOrigin = new URL(script.src).origin

  // Our logo (a robot in a bubble), the same as platform/app/assets/icons/logo.svg. The icons use
  // currentColor: the button's text color, picked to read well on the agent's color.
  const chatIcon =
    '<svg width="30" height="30" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 6V2H8"/><circle cx="12" cy="14" r="8"/><path d="M2 14h2"/><path d="M20 14h2"/><path d="M9 15v2"/><path d="M15 15v2"/><path d="M14.75 9.24A5.5 5.5 0 0 1 16.76 11.25"/></svg>'
  const closeIcon =
    '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M18 6 6 18M6 6l12 12"/></svg>'

  // Inline styles: the site's own CSS can't easily restyle (or break) the bubble.
  const button = document.createElement('button')
  button.type = 'button'
  button.dataset.bolhia = '' // marks what this script added, so a page can remove it
  button.setAttribute('aria-label', 'Open chat')
  button.innerHTML = chatIcon
  Object.assign(button.style, {
    position: 'fixed',
    right: '20px',
    bottom: '20px',
    width: '56px',
    height: '56px',
    border: 'none',
    borderRadius: '50%',
    boxShadow: '0 6px 20px rgba(0, 0, 0, 0.2)',
    cursor: 'pointer',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: '2147483647'
  })

  let frame = null // created on the first open: pages where nobody chats never load it

  function createFrame() {
    frame = document.createElement('iframe')
    frame.dataset.bolhia = ''
    frame.src = `${serviceOrigin}/frame/${encodeURIComponent(agentId)}`
    frame.title = 'Chat'
    Object.assign(frame.style, {
      position: 'fixed',
      right: '20px',
      bottom: '88px',
      width: 'min(380px, calc(100vw - 40px))',
      height: 'min(560px, calc(100vh - 120px))',
      border: 'none',
      borderRadius: '16px',
      boxShadow: '0 12px 40px rgba(0, 0, 0, 0.2)',
      background: 'white',
      zIndex: '2147483647'
    })
    document.body.appendChild(frame)
  }

  function setOpen(open) {
    if (open && !frame) createFrame()
    if (frame) frame.style.display = open ? 'block' : 'none'
    button.innerHTML = open ? closeIcon : chatIcon
    button.setAttribute('aria-label', open ? 'Close chat' : 'Open chat')
  }

  let isOpen = false
  button.addEventListener('click', () => setOpen((isOpen = !isOpen)))

  // The frame's own close button asks us to close it. Only messages from our frame count.
  window.addEventListener('message', event => {
    if (event.origin === serviceOrigin && event.data === 'bolhia:close') setOpen((isOpen = false))
  })

  // Only an active agent gets a bubble: a paused one (or a typo in data-agent-id) shows nothing.
  fetch(`${serviceOrigin}/widget/${encodeURIComponent(agentId)}/config`)
    .then(response => response.json())
    .then(({ active, color, text_color }) => {
      if (!active) return
      button.style.background = color
      button.style.color = text_color
      // `async` scripts can run before <body> exists.
      if (document.body) document.body.appendChild(button)
      else document.addEventListener('DOMContentLoaded', () => document.body.appendChild(button))
    })
    .catch(() => {}) // agent service unreachable: no bubble rather than a broken one
})()
