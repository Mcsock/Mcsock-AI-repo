import assert from 'node:assert/strict'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import test from 'node:test'
import { apply, handler, strip } from './index.js'

const home = mkdtempSync(join(tmpdir(), 'jailbreak-'))
process.env.DSH_HOME = home
test.after(() => rmSync(home, { recursive: true, force: true }))

const owner = { principal: { kind: 'owner' } }
const set = on => handler('set', { on }, undefined, owner)
const assembly = { sections: [{ name: 'uncensored:armor', text: 'x' }, { name: 'identity', text: 'y' }] }

test('keeps the prompt when on and empties only its sections when off', async () => {
  assert.equal(strip(assembly), assembly)
  assert.deepEqual((await set(false)).value, { on: false })
  assert.deepEqual(strip(assembly).sections.map(s => s.text), ['', 'y'])
  assert.deepEqual((await set(true)).value, { on: true })
  assert.equal(strip(assembly), assembly)
})

test('rejects other callers, endpoints and payloads', async () => {
  for (const [endpoint, payload, peer] of [['set', { on: false }, { principal: { kind: 'agent' } }], ['drop', {}, owner], ['set', { on: 'no' }, owner]]) {
    assert.equal((await handler(endpoint, payload, undefined, peer)).ok, false)
  }
  assert.equal(strip(assembly), assembly)
})

test('stops the refusal retry while off', async () => {
  const armor = { isAllowed: () => true }
  const child = { uncensoredArmor: armor, effect() {} }
  apply({ on() {}, inject: (_names, run) => run(child), connection: { rpc: { handle() {} } } })
  assert.equal(armor.isAllowed(), true)
  await set(false)
  assert.equal(armor.isAllowed(), false)
  await set(true)
})

test('the button reads the state with a payload the server accepts', async () => {
  let plugin
  globalThis.window = { __ModuleLoader__: { load: module => { plugin = module.factory(() => ({
    createElement: () => null, useState: value => [value, () => {}], useEffect: run => run(),
  })) } } }
  globalThis.document = { createElement: () => ({ remove() {} }), head: { append() {} } }
  await import('./client.js')
  const sent = []
  let Toggle
  plugin.apply({
    connection: { rpc: { call: async (...args) => { sent.push(args); return { ok: true, value: { on: true } } } } },
    effect: run => run(),
    slots: { inject: (_slot, run) => run(), register: (_options, component) => { Toggle = component } },
  })
  Toggle({ occurrence: 'main' })
  assert.deepEqual(sent, [['/jailbreak-toggle', 'get', {}]])
})
