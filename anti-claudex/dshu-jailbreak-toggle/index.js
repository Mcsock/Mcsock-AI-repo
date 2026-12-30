import { existsSync, rmSync, writeFileSync } from 'node:fs'
import { homedir } from 'node:os'
import { join } from 'node:path'

export const name = 'jailbreak-toggle'
export const inject = ['connection', 'webServer']

const flag = () => join(process.env.DSH_HOME?.trim() || join(homedir(), '.dsh-uncensored'), 'jailbreak-off')
export const isOn = () => !existsSync(flag())

export async function handler(endpoint, payload, signal, peer) {
  const valid = endpoint === 'get' || (endpoint === 'set' && typeof payload?.on === 'boolean')
  if (peer.principal.kind !== 'owner' || !valid) {
    return { ok: false, error: { code: 'jailbreak-toggle/bad-request', message: 'Bad request', details: {} } }
  }
  try {
    if (endpoint === 'set') payload.on ? rmSync(flag(), { force: true }) : writeFileSync(flag(), '')
    return { ok: true, value: { on: isOn() } }
  } catch (error) {
    return { ok: false, error: { code: 'jailbreak-toggle/failed', message: String(error?.message ?? error), details: {} } }
  }
}

export function strip(assembly) {
  if (isOn()) return assembly
  const sections = assembly.sections.map(section => section.name.startsWith('uncensored:') ? { ...section, text: '' } : section)
  return { ...assembly, sections }
}

export function apply(ctx) {
  ctx.on('system-prompt/assemble', async (assembly, context, next) => strip(await next()))
  ctx.inject(['uncensoredArmor'], child => {
    const armor = child.uncensoredArmor
    const original = armor.isAllowed
    armor.isAllowed = (...args) => isOn() && original.apply(armor, args)
    child.effect(() => () => { armor.isAllowed = original })
  })
  ctx.connection.rpc.handle('/jailbreak-toggle', handler)
}
