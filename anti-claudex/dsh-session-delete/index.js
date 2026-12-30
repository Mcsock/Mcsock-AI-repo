export const name = 'session-delete'
export const inject = ['agents', 'connection', 'webServer', 'workspaceRegistry']

export function handler(registry) {
  return async (endpoint, payload, signal, peer) => {
    const sessionId = payload?.sessionId
    if (peer.principal.kind !== 'owner' || endpoint !== 'remove' || typeof sessionId !== 'string' || !sessionId) {
      return { ok: false, error: { code: 'session-delete/bad-request', message: 'Bad request', details: {} } }
    }
    try {
      return { ok: true, value: await registry.deleteSession(sessionId) }
    } catch (error) {
      return { ok: false, error: { code: 'session-delete/failed', message: String(error?.message ?? error), details: {} } }
    }
  }
}

export function releaseOnStop(ctx) {
  const owned = new Map()
  for (const method of ['create', 'resume']) {
    const original = ctx.agents[method]
    ctx.agents[method] = async function (options) {
      const handle = await original.call(this, options)
      owned.set(handle.agent.id, handle.dispose)
      return handle
    }
    ctx.effect(() => () => { ctx.agents[method] = original })
  }
  ctx.on('workspace/session-stop', async ({ sessionIds }) => {
    for (const id of sessionIds) {
      await owned.get(id)?.()
      owned.delete(id)
    }
  })
}

export function apply(ctx) {
  releaseOnStop(ctx)
  ctx.connection.rpc.handle('/session-delete', handler(ctx.workspaceRegistry))
}
