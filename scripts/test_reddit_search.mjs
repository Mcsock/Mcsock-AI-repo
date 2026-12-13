import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'

const url = new URL('../personal-config/opencli/clis/reddit/search.js', import.meta.url)
const source = readFileSync(url, 'utf8').replaceAll('\r\n', '\n')
const reader = source.slice(source.indexOf('async function collectPosts'), source.indexOf('\ncli({'))

async function check({ text = '', challenge = false, frame = false, path = '/search/', posts = [] } = {}) {
    const origin = 'https://www.reddit.com'
    const card = {
        getClientRects: () => [1],
        closest: () => null,
        querySelectorAll: () => [],
        querySelector: () => null
    }
    const document = {
        body: { innerText: text },
        querySelector: selector => selector === '#challenge-form' && challenge,
        querySelectorAll(selector) {
            if (selector.startsWith('iframe')) {
                return frame ? [{ closest: () => frame === 'badge', getClientRects: () => [1] }] : []
            }
            assert.ok(selector.includes('[data-testid="post-title"]'))
            return posts.map(([host, id, sub = 'Python']) => ({
                closest: parent => parent.includes('[data-testid="search-post-with-content-preview"]') ? card : null,
                origin: host || origin,
                pathname: '/r/' + sub + '/comments/' + id + '/slug/',
                innerText: 'Post ' + id
            }))
        }
    }
    const result = await runInNewContext(reader + '\ncollectPosts(2,"python")', {
        document, location: { origin, pathname: path }, getComputedStyle: () => ({ visibility: 'visible' })
    })
    return result.error || result.rows.map(row => row.id).join(',')
}

assert.equal(await check({ text: 'No results found' }), '')
assert.equal(await check({ text: 'Too many requests' }), 'rate')
assert.equal(await check({ text: "You've been blocked by network security" }), 'blocked')
assert.equal(await check({ challenge: true }), 'blocked')
assert.equal(await check({ frame: true }), 'blocked')
assert.equal(await check({ path: '/login/' }), 'login')
assert.equal(await check({ path: '/other/' }), 'redirect')
assert.equal(await check({
    frame: 'badge',
    posts: [['https://example.org', 'bad'], ['', 'other', 'news'], ['', 'first'], ['', 'first'], ['', 'second'], ['', 'third']]
}), 'first,second')
console.log('8 Reddit search checks passed')
