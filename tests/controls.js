async page => {
  // Run with playwright-cli run-code --filename=tests/controls.js against the open preview.
  const url = page.url()
  const failures = []
  const checked = []
  const requireTrue = (pass, what) => { if (!pass) throw new Error(what) }
  const errors = e => failures.push(e.message)
  const http = r => { if (r.status() >= 400) failures.push(r.url()) }
  const requests = r => { if (r.url().split('/')[2] !== url.split('/')[2]) failures.push(r.url()) }
  page.on('pageerror', errors)
  page.on('response', http)
  page.on('request', requests)
  const key = value => page.keyboard.press(value)
  const button = name => page.getByRole('button', {name, exact: true})
  const modal = page.locator('dialog')
  const readImage = async locator => {
    await locator.waitFor({state: 'visible'})
    const image = await locator.elementHandle()
    try {
      await page.waitForFunction(i => i.complete && i.naturalWidth && i.currentSrc === i.src,
        image, {timeout: 10000})
      return await image.evaluate(async i => { await i.decode(); return i.currentSrc })
    } finally {
      await image.dispose()
    }
  }
  const open = async trigger => {
    await trigger.focus()
    await key('Enter')
    await modal.waitFor()
    return async () => {
      await key('Escape')
      await modal.waitFor({state: 'detached'})
      requireTrue(await trigger.evaluate(b => document.activeElement === b), 'Lost focus after closing a dialog')
    }
  }
  try {
    await page.emulateMedia({reducedMotion: 'reduce'})
    for (const [width, height] of [[1440, 900], [390, 844]]) {
      await page.setViewportSize({width, height})
      await page.goto(url, {waitUntil: 'networkidle'})
      requireTrue(await page.evaluate(() => {
        const video = document.querySelector('.monitor video')
        return video.paused && !video.currentSrc && video.networkState !== video.NETWORK_NO_SOURCE &&
          !video.querySelector('source') && document.querySelector('audio').paused &&
          document.documentElement.scrollWidth === innerWidth
      }), 'Motion, sound or width on first load')
      await button('Play gameplay').click()
      await page.waitForFunction(() => document.querySelector('.monitor video').currentTime > .05)
      requireTrue(await page.locator('.monitor video').evaluate(v => {
        const types = Array.from(v.querySelectorAll('source'), s => s.type)
        return types.join(',') === 'video/webm,video/mp4' && !v.error
      }), 'Both video formats should be available after playback starts')
      await button('Pause gameplay').click()
      await button('Sound off · Play Saturday Lawn').click()
      await page.waitForFunction(() => document.querySelector('audio').currentTime > .05)
      const close = await open(page.locator('.cta').first())
      await page.waitForFunction(() => document.querySelector('dialog video')?.currentTime > .05)
      const cut = await modal.locator('video').evaluate(v => {
        v.textTracks[0].mode = 'showing'
        return {w: v.videoWidth, h: v.videoHeight, seconds: v.duration, musicPaused: document.querySelector('audio').paused}
      })
      requireTrue(cut.seconds === 30 && cut.musicPaused && cut.w === (width > height ? 1280 : 720), 'Trailer cut')
      await page.waitForFunction(() => document.querySelector('dialog video').textTracks[0].cues?.length > 5)
      await close()
      await page.waitForFunction(() => !document.querySelector('audio').paused)
      await button('Sound on · Pause Saturday Lawn').click()
      const closeField = await open(page.locator('.expand'))
      await page.waitForFunction(() => document.querySelector('dialog video')?.currentTime > 0)
      await closeField()
      if (width === 390) {
        await button('Open navigation').click()
        await key('Escape')
        await button('Open navigation').click()
      }
      await page.getByRole('link', {name: 'Battlefields', exact: true}).click()
      for (const map of await page.locator('.theater').all()) {
        const dismiss = await open(map)
        await readImage(modal.locator('img'))
        await dismiss()
      }
      for (const defender of await page.locator('.roster button').all()) {
        await defender.click()
        for (const tier of await page.locator('.upgrades button').all()) {
          await tier.click()
          await button('Rotate unit right').click()
          await readImage(page.locator('.turntable img'))
          requireTrue(await tier.getAttribute('aria-pressed') === 'true', 'Preview selection')
        }
        await button('Base unit').click()
      }
      const closeGallery = await open(page.locator('.spotlight button'))
      const shots = new Set()
      for (let i = 0; i < 9; i++) {
        await key('ArrowRight')
        shots.add(await readImage(modal.locator('img')))
        requireTrue((await modal.locator('em').innerText()).includes('Captured'), 'Missing caption')
      }
      requireTrue(shots.size === 9, 'Gallery navigation')
      await closeGallery()
      await page.locator('summary').last().click()
      await page.getByRole('link', {name: 'Back to top'}).click()
      checked.push({width, cut, screenshots: shots.size})
    }
    requireTrue(!failures.length, failures.join(', '))
    return checked
  } finally {
    page.off('pageerror', errors)
    page.off('response', http)
    page.off('request', requests)
    await page.emulateMedia({reducedMotion: 'no-preference'})
  }
}
