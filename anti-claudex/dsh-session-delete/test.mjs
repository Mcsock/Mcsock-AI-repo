import assert from 'node:assert/strict'
import test from 'node:test'
import { handler, releaseOnStop } from './index.js'

const owner = { principal: { kind: 'owner' } }
const registry = {
  async deleteSession(id) {
    if (id === 'missing') throw new Error('unknown session')
    return [id, 'child']
  },
}

test('deletes a session and its children', async () => {
  assert.deepEqual(await handler(registry)('remove', { sessionId: 'a' }, undefined, owner), { ok: true, value: ['a', 'child'] })
})

test('refuses a bad request or another principal', async () => {
  for (const [endpoint, payload, peer] of [['remove', {}, owner], ['other', { sessionId: 'a' }, owner], ['remove', { sessionId: 'a' }, { principal: { kind: 'guest' } }]]) {
    assert.equal((await handler(registry)(endpoint, payload, undefined, peer)).ok, false)
  }
})

test('reports a failed deletion', async () => {
  const result = await handler(registry)('remove', { sessionId: 'missing' }, undefined, owner)
  assert.equal(result.error.message, 'unknown session')
})

test('releases an open session before the deletion', async () => {
  const disposed = []
  let stop
  const open = async id => ({ agent: { id }, dispose: async () => { disposed.push(id) } })
  const ctx = { agents: { create: open, resume: open }, effect() {}, on: (_event, listener) => { stop = listener } }
  releaseOnStop(ctx)
  await ctx.agents.create('a')
  await ctx.agents.resume('b')
  await stop({ sessionIds: ['a', 'b', 'never-opened'] })
  await stop({ sessionIds: ['a'] })
  assert.deepEqual(disposed, ['a', 'b'])
})
