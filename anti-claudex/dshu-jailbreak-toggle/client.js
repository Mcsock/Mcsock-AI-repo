window.__ModuleLoader__.load({
  id: 'dshu-jailbreak-toggle',
  factory(require) {
    const { createElement: h, useEffect, useState } = require('react')
    const CSS = `
      .jailbreak-anchor{display:inline-flex;min-width:0;font-size:calc(var(--dsh-content-font-size-secondary,13px) - 1px);line-height:calc(20px + var(--dsh-content-font-delta-secondary,0px))}
      .jailbreak-pill{display:inline-flex;align-items:center;gap:4px;box-sizing:border-box;padding:1px 6px;border:none;border-radius:var(--dsw-radius-sm);background:none;color:var(--dsw-alias-label-tertiary);font:inherit;line-height:inherit;white-space:nowrap;cursor:pointer}
      .jailbreak-pill svg{flex:none;width:14px;height:14px}
      .jailbreak-pill:hover{background:var(--dsw-alias-interactive-bg-hover);color:var(--dsw-alias-label-secondary)}
      .jailbreak-pill:focus-visible{outline:var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color);outline-offset:2px}
      .jailbreak-pill:disabled{cursor:progress}
    `
    return {
      name: 'jailbreak-toggle',
      inject: ['connection', 'slots'],
      apply(ctx) {
        const call = async (endpoint, payload = {}) => {
          const result = await ctx.connection.rpc.call('/jailbreak-toggle', endpoint, payload)
          if (!result.ok) throw new Error(result.error.message)
          return result.value.on
        }
        const shield = on => h('svg', { width: 14, height: 14, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 1.8, strokeLinecap: 'round', strokeLinejoin: 'round', 'aria-hidden': true },
          h('path', { d: 'M12 3 4.5 6v5.5c0 4.6 3.2 8 7.5 9.5 4.3-1.5 7.5-4.9 7.5-9.5V6z' }),
          on ? null : h('path', { d: 'm8.8 12 2.2 2.2 4.2-4.4' }))
        const Toggle = ({ occurrence }) => {
          const [on, setOn] = useState(null)
          const [busy, setBusy] = useState(false)
          const [failed, setFailed] = useState('')
          const run = async (endpoint, payload) => {
            setBusy(true)
            try {
              setOn(await call(endpoint, payload))
              setFailed('')
            } catch (error) {
              setFailed(String(error.message ?? error))
            }
            setBusy(false)
          }
          useEffect(() => { run('get') }, [])
          if (occurrence === 'embedded') return null
          const text = failed ? 'Jailbreak ?' : on === null ? 'Jailbreak' : on ? 'Jailbreak on' : 'Jailbreak off'
          return h('span', { className: 'jailbreak-anchor' }, h('button', {
            type: 'button',
            className: 'jailbreak-pill',
            disabled: busy,
            'aria-pressed': on === true,
            title: failed || 'Built-in jailbreak prompt. A change applies from the next message.',
            onClick: () => run(on === null ? 'get' : 'set', { on: !on }),
          }, shield(on), h('span', null, text)))
        }
        ctx.effect(() => {
          const style = document.createElement('style')
          style.textContent = CSS
          document.head.append(style)
          return () => style.remove()
        })
        ctx.slots.inject('conversation.composer.dock', () => ctx.slots.register({ name: 'conversation.composer.dock', id: 'spending', order: 3, priority: -1 }, Toggle))
      },
    }
  },
})
