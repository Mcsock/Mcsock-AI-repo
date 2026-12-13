import { cli, Strategy } from '@jackwener/opencli/registry'
import { ArgumentError, AuthRequiredError, CliError, CommandExecutionError } from '@jackwener/opencli/errors'

async function collectPosts(limit, community) {
    const rows = new Map()
    const wait = ms => new Promise(resolve => setTimeout(resolve, ms))
    const home = 'https://www.reddit.com'
    let unchanged = 0
    for (let round = 0; round < 12; round++) {
        const notice = (document.body?.innerText || '').slice(0, 1200)
        if (/^(too many requests|rate limit exceeded)/im.test(notice)) return { error: 'rate' }
        const verification = [...document.querySelectorAll('iframe[src*="hcaptcha"], iframe[src*="recaptcha"]')].some(frame =>
            !frame.closest('.grecaptcha-badge') && frame.getClientRects().length && getComputedStyle(frame).visibility !== 'hidden')
        if (verification || document.querySelector('#challenge-form') ||
            /^(access denied|blocked by network security|you.ve been blocked|verify you are human|security verification|whoa there, pardner)/im.test(notice)) return { error: 'blocked' }
        if (/^\/(?:account\/)?login\b/.test(location.pathname)) return { error: 'login' }
        if (location.origin !== home || !/\/search\/?$/.test(location.pathname)) return { error: 'redirect' }
        const previous = rows.size
        for (const title of document.querySelectorAll('main a[data-testid="post-title"], main a[data-testid="post-title-text"]')) {
            const card = title.closest('[data-testid="search-post-with-content-preview"], [data-testid="search-post-unit"], [data-testid="sdui-post-unit"]')
            if (!card || !card.getClientRects().length || card.closest('shreddit-ad-post, [data-promoted="true"]')) continue
            const path = title.pathname
            const match = /^\/r\/([a-z0-9_]+)\/comments\/([a-z0-9]+)(?:\/|$)/i.exec(path)
            const label = title.innerText.trim()
            if (!match || title.origin !== home || !label || rows.has(match[2])) continue
            if (community && match[1].toLowerCase() !== community.toLowerCase()) continue
            const counter = card.querySelectorAll('[data-testid="search-counter-row"] faceplate-number')
            const numberAt = i => {
                const value = counter[i]?.getAttribute('number')
                return /^-?\d+$/.test(value) ? Number(value) : null
            }
            const time = card.querySelector('faceplate-timeago, time')
            const stamp = Date.parse(time?.getAttribute('ts') || time?.getAttribute('datetime') || '')
            const preview = [...card.querySelectorAll('a[href]')].find(link =>
                link.origin === home && link.pathname === path && !link.hasAttribute('data-testid') &&
                link.innerText.trim() && link.innerText.trim() !== label)
            const author = card.querySelector('a[href^="/user/"]')?.innerText.trim() || ''
            rows.set(match[2], {
                id: match[2], title: label, subreddit: 'r/' + match[1], author,
                score: numberAt(0), comments: numberAt(1), url: home + path,
                created_utc: Number.isFinite(stamp) ? Math.floor(stamp / 1000) : null,
                selftext: preview?.innerText.trim() || '', post_hint: '', url_overridden_by_dest: '',
                preview_image_url: '', gallery_urls: []
            })
            if (rows.size === limit) break
        }
        if (rows.size >= limit) break
        if (!rows.size && /no (?:results|posts) found|couldn.t find any results|không tìm thấy kết quả/i.test(notice)) return { rows: [] }
        unchanged = rows.size === previous ? unchanged + 1 : 0
        if (unchanged >= 3 && rows.size) break
        if (rows.size) window.scrollTo(0, document.documentElement.scrollHeight)
        await wait(rows.size ? 900 : 450)
    }
    return rows.size ? { rows: [...rows.values()] } : { error: 'markup' }
}

cli({
    site: 'reddit',
    name: 'search',
    access: 'read',
    description: 'Search Reddit posts using visible result cards',
    domain: 'www.reddit.com',
    navigateBefore: false,
    strategy: Strategy.COOKIE,
    browser: true,
    args: [
        { name: 'query', type: 'string', required: true, positional: true, help: 'Reddit search query' },
        { name: 'subreddit', type: 'string', default: '', help: 'Restrict results to a subreddit' },
        { name: 'sort', type: 'string', default: 'relevance', help: 'relevance, hot, top, new, comments' },
        { name: 'time', type: 'string', default: 'all', help: 'hour, day, week, month, year, all' },
        { name: 'limit', type: 'int', default: 15 }
    ],
    columns: ['id', 'title', 'subreddit', 'author', 'score', 'comments', 'url', 'created_utc', 'selftext', 'post_hint', 'url_overridden_by_dest', 'preview_image_url', 'gallery_urls'],
    func: async (page, args) => {
        const query = String(args.query ?? '').trim()
        const sub = String(args.subreddit ?? '').trim().replace(/^r\//i, '')
        const limit = Number(args.limit ?? 15)
        if (!query || !/^[a-zA-Z0-9_]*$/.test(sub)) throw new ArgumentError('Invalid query or subreddit')
        if (!Number.isInteger(limit) || limit < 1 || limit > 1000) throw new ArgumentError('Limit must be 1 to 1000')
        const url = new URL((sub ? '/r/' + sub : '') + '/search/', 'https://www.reddit.com')
        url.search = new URLSearchParams({ q: query, type: 'posts', sort: args.sort || 'relevance', t: args.time || 'all' })
        if (sub) url.searchParams.set('restrict_sr', '1')
        await page.goto(url.href)
        const raw = await page.evaluate('(' + collectPosts.toString() + ')(' + limit + ',' + JSON.stringify(sub) + ')')
        const result = raw?.session && raw.data ? raw.data : raw
        if (result?.error === 'login') throw new AuthRequiredError('reddit.com', 'Sign in on Reddit')
        if (result?.error === 'rate') throw new CliError('RATE_LIMITED', 'Reddit rate limited search')
        if (result?.error === 'blocked') throw new CliError('SECURITY_BLOCK', 'Reddit requires security verification')
        if (!Array.isArray(result?.rows)) throw new CommandExecutionError('No readable Reddit search cards (' + (result?.error || 'invalid response') + ')')
        return result.rows
    }
})
