// Writes docs/figures/phase1_replay.png: the app mid-race, from headless Chrome driven over the
// DevTools protocol, with Node's own WebSocket, so it needs no new dependency.
//   pnpm screenshot                         the live demo
//   pnpm screenshot http://localhost:4173   anything else, e.g. `pnpm preview`
// Chrome comes from $CHROME, else `google-chrome` on the PATH.
// Not byte-identical from run to run: the race plays in real time, so the cars are wherever the
// clock has got to when the picture is taken.
import { spawn } from 'node:child_process'
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const url = process.argv[2] ?? 'https://pitwall-tan.vercel.app/'
const out = new URL('../../docs/figures/phase1_replay.png', import.meta.url)
const port = 9400 + Math.floor(Math.random() * 500)
// 6 s at 10x is about a minute of racing: the field has spread out of the first chicane
const PLAY_MS = 6000

// the race time as the page shows it, e.g. "1:02 / 1:16:32"
const raceTime = 'document.querySelector(".race-time")?.textContent ?? "unknown"'

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms))
const profile = mkdtempSync(join(tmpdir(), 'pitwall-shot-'))
const chrome = spawn(
  process.env.CHROME ?? 'google-chrome',
  ['--headless=new', `--remote-debugging-port=${String(port)}`, `--user-data-dir=${profile}`],
  { stdio: 'ignore' },
)

try {
  const page = await firstPage(port)
  const ws = new WebSocket(page.webSocketDebuggerUrl)
  await new Promise((resolve, reject) => {
    ws.onopen = resolve
    ws.onerror = reject
  })
  const waiting = new Map()
  let id = 0
  ws.onmessage = (event) => {
    const message = JSON.parse(String(event.data))
    waiting.get(message.id)?.(message)
  }
  const send = (method, params = {}) =>
    new Promise((resolve, reject) => {
      id += 1
      waiting.set(id, (message) => {
        if (message.error) reject(new Error(`${method}: ${message.error.message}`))
        else resolve(message.result)
      })
      ws.send(JSON.stringify({ id, method, params }))
    })
  const evaluate = async (expression) =>
    (await send('Runtime.evaluate', { expression, returnByValue: true })).result.value

  await send('Emulation.setDeviceMetricsOverride', {
    width: 1280,
    height: 760,
    deviceScaleFactor: 1,
    mobile: false,
  })
  await send('Page.navigate', { url })
  // the race file is 1 MB compressed: wait for the controls rather than a fixed time
  for (let tries = 0; !(await evaluate('!!document.querySelector("[aria-pressed]")')); tries++) {
    if (tries > 60) throw new Error(`no race view at ${url} after 30 s`)
    await sleep(500)
  }
  await evaluate(
    '[...document.querySelectorAll("button")].find((b) => b.textContent === "10×").click()',
  )
  await sleep(PLAY_MS)
  const { data } = await send('Page.captureScreenshot', { format: 'png' })
  writeFileSync(out, Buffer.from(data, 'base64'))
  console.log(`wrote ${fileURLToPath(out)} (race time ${await evaluate(raceTime)})`)
  ws.close()
} finally {
  // Chrome writes to its profile until it has really gone, so wait before removing it
  const exited = new Promise((resolve) => chrome.once('exit', resolve))
  chrome.kill()
  await exited
  rmSync(profile, { recursive: true, force: true })
}

async function firstPage(debugPort) {
  for (let tries = 0; tries < 40; tries++) {
    try {
      const targets = await (await fetch(`http://127.0.0.1:${String(debugPort)}/json`)).json()
      const page = targets.find((target) => target.type === 'page')
      if (page) return page
    } catch {
      // Chrome isn't listening yet
    }
    await sleep(250)
  }
  throw new Error('headless Chrome did not start')
}
