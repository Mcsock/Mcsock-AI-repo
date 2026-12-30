window.__ModuleLoader__.load({
  id: 'dsh-session-delete',
  factory() {
    return {
      name: 'session-delete',
      inject: ['connection', 'contextMenus'],
      apply(ctx) {
        const button = (text, color) => {
          const element = document.createElement('button')
          element.value = text
          element.textContent = text
          element.style.cssText = `padding:6px 14px;cursor:pointer;font:inherit;background:transparent;border:1px solid var(--dsw-alias-border-l4);border-radius:var(--dsw-radius-md);color:${color}`
          return element
        }
        const confirmed = title => new Promise(resolve => {
          const dialog = document.createElement('dialog')
          dialog.style.cssText = 'position:fixed;inset:0;margin:auto;height:fit-content;max-width:380px;padding:20px;background:var(--dsw-alias-bg-layer-2);color:var(--dsw-alias-label-primary);border:1px solid var(--dsw-alias-border-l4);border-radius:var(--dsw-radius-lg);font-size:14px'
          const heading = document.createElement('h3')
          heading.textContent = 'Delete session?'
          heading.style.cssText = 'margin:0 0 8px;font-size:16px'
          const body = document.createElement('p')
          body.textContent = `"${title}" and its subagent sessions will be permanently deleted. This cannot be undone.`
          body.style.cssText = 'margin:0 0 16px;overflow-wrap:anywhere;color:var(--dsw-alias-label-secondary)'
          const form = document.createElement('form')
          form.method = 'dialog'
          form.style.cssText = 'display:flex;justify-content:flex-end;gap:8px'
          form.append(button('Keep', 'var(--dsw-alias-label-primary)'), button('Delete', 'var(--dsw-alias-state-error-primary)'))
          dialog.append(heading, body, form)
          dialog.addEventListener('close', () => {
            dialog.remove()
            resolve(dialog.returnValue === 'Delete')
          })
          document.body.append(dialog)
          dialog.showModal()
        })
        const remove = async (sessionId, title) => {
          if (!await confirmed(title || sessionId)) return
          try {
            const result = await ctx.connection.rpc.call('/session-delete', 'remove', { sessionId })
            if (!result.ok) throw new Error(result.error.message)
            window.location.reload()
          } catch (error) {
            window.alert(`Delete failed: ${error.message}`)
          }
        }
        ctx.effect(() => ctx.contextMenus.register({
          id: 'session-delete',
          target: 'session',
          order: 700,
          resolve: ({ sessionId, displayTitle }) => [{
            id: 'delete',
            label: 'Delete session',
            icon: { key: 'workspace.delete' },
            danger: true,
            separatorBefore: true,
            afterContent: true,
            run: () => { remove(sessionId, displayTitle) },
          }],
        }))
      },
    }
  },
})
