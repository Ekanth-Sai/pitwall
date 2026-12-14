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
const browser = process.env.CHROME ?? 'google-chrome'
const chrome = spawn(
  browser,
  ['--headless=new', `--remote-debugging-port=${String(port)}`, `--user-data-dir=${profile}`],
  { stdio: 'ignore' },
)
// listened for from the start: Chrome can fail to start or quit before anything waits for it
const gone = new Promise((resolve) => {
  chrome.once('exit', resolve)
  chrome.once('error', resolve)
})
const failed = new Promise((_, reject) => {
  chrome.once('error', (error) => {
    reject(new Error(`could not run ${browser} (${error.message}); set $CHROME to Chrome's path`))
  })
  chrome.once('exit', (code, signal) => {
    reject(new Error(`${browser} quit before the screenshot (${String(code ?? signal)})`))
  })
})
// handled here too, so a quit after a successful run isn't an unhandled rejection
failed.catch(() => undefined)

try {
  const page = await Promise.race([firstPage(port), failed])
  const ws = new WebSocket(page.webSocketDebuggerUrl)
  await new Promise((resolve, reject) => {
    ws.onopen = resolve
    ws.onerror = reject
  })
  // calls sent and not yet answered; a reply is matched to one by comparing ids
  const pending = []
  let id = 0
  ws.onmessage = (event) => {
    const message = JSON.parse(String(event.data))
    // events have no id, and a reply is answered once
    const at = pending.findIndex((call) => call.id === message.id)
    if (at === -1) return
    const [call] = pending.splice(at, 1)
    call?.answer(message)
  }
  const send = (method, params = {}) =>
    new Promise((resolve, reject) => {
      id += 1
      pending.push({
        id,
        answer: (message) => {
          if (message.error) reject(new Error(`${method}: ${message.error.message}`))
          else resolve(message.result)
        },
      })
      ws.send(JSON.stringify({ id, method, params }))
    })
  // CDP reports an exception thrown in the page as `exceptionDetails`, not as an error
  const evaluate = async (expression) => {
    const { result, exceptionDetails } = await send('Runtime.evaluate', {
      expression,
      returnByValue: true,
    })
    if (exceptionDetails) {
      throw new Error(`in the page: ${exceptionDetails.exception?.description ?? expression}`)
    }
    return result.value
  }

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
  const clicked = await evaluate(`{
    const button = [...document.querySelectorAll("button")].find((b) => b.textContent === "10×")
    button?.click()
    button !== undefined
  }`)
  // without it the picture would be taken at 1×, a few seconds in, and look like success
  if (!clicked) throw new Error('no 10× button on the page')
  await sleep(PLAY_MS)
  const { data } = await send('Page.captureScreenshot', { format: 'png' })
  writeFileSync(out, Buffer.from(data, 'base64'))
  console.log(`wrote ${fileURLToPath(out)} (race time ${await evaluate(raceTime)})`)
  ws.close()
} finally {
  // Chrome writes to its profile until it has really gone, so wait before removing it
  chrome.kill()
  await gone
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
