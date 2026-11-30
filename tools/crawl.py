import asyncio, aiohttp, re, sys, html, random
shard, nshards = int(sys.argv[1]), int(sys.argv[2])
keys = [k.strip() for k in open('feeds/keys-todo.txt') if k.strip()][shard::nshards]
OG = lambda h, p: (re.search(r'<meta[^>]+property="%s"[^>]+content="([^"]*)"' % p, h) or re.search(r'<meta[^>]+content="([^"]*)"[^>]+property="%s"' % p, h))
def clean(s): return re.sub(r'\s+', ' ', html.unescape(s or '')).strip()
async def one(s, sem, k, out):
    for attempt in range(4):
        async with sem:
            try:
                async with s.get('https://dollarclassics.com/b/' + k, timeout=aiohttp.ClientTimeout(total=40)) as r:
                    if r.status != 200:
                        await asyncio.sleep(2 + attempt * 3); continue
                    buf = b''
                    async for c in r.content.iter_chunked(16384):
                        buf += c
                        if b'</head>' in buf or len(buf) > 200000: break
                    h = buf.decode('utf8', 'ignore')
            except Exception:
                await asyncio.sleep(2 + attempt * 3); continue
        im, t = OG(h, 'og:image'), OG(h, 'og:title')
        if not im or not t: await asyncio.sleep(1 + attempt); continue
        img = re.sub(r'^https://payhip\.com/cdn-cgi/image/[^/]*/', '', html.unescape(im.group(1))).split('?')[0]
        title = clean(t.group(1))
        d = OG(h, 'og:description'); desc = clean(d.group(1)) if d else ''
        if len(desc) < 40: desc = title + ' – a public-domain classic, delivered as PDF and EPUB ebook files for instant download. Read it on any device.'
        row = [k, title[:150], desc[:900], 'https://dollarclassics.com/b/' + k, img, 'in_stock', '1.99 USD', 'new', 'Dollar Classics', 'no', '784', 'Books > eBooks > Novels', 'no']
        out.append('\t'.join(x.replace('\t', ' ') for x in row)); return
    print('FAIL', k, flush=True)
async def main():
    out = []; sem = asyncio.Semaphore(12)
    async with aiohttp.ClientSession(headers={'User-Agent': 'Mozilla/5.0 (compatible; DollarClassicsFeedBot/1.0)'}) as s:
        for i in range(0, len(keys), 600):
            await asyncio.gather(*[one(s, sem, k, out) for k in keys[i:i+600]])
            print(shard, i + 600, len(out), flush=True)
    open('part-%d.tsv' % shard, 'w').write('\n'.join(out) + '\n')
asyncio.run(main())
