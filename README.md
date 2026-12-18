# [Plastic Front](https://plasticfront.remnantsecurity.com/)

They stole your bottle cap.

[Watch the trailer and explore the battlefields](https://plasticfront.remnantsecurity.com/) or [jump straight to the squad guide](https://plasticfront.remnantsecurity.com/#field-guide).

![Plastic Front cover illustration of a green toy soldier and a red bottle cap](og-image.png)

Plastic Front is a toy soldier tower defense game in development for Mac and Linux. There’s no public game download or release date yet.

## The public site

I put the cover art and a little window of real gameplay side by side. Pick a battlefield to see how the routes work. In the field guide you can turn each of five defenders around and compare its two final upgrades.

![Preview of the bazooka trooper with Rapid Barrage selected](.github/screenshots/field-guide.webp)

*The interactive unit guide on the desktop site, captured in Chrome on December 17, 2026.*

This repository contains the static GitHub Pages release. Run `python3 -IB -m unittest discover tests -v` to check it. With the site open in Playwright CLI, `playwright-cli run-code --filename=tests/controls.js` checks the controls at desktop and phone widths.

[Remnant Security](https://remnantsecurity.com/) · [Support](mailto:iantrimble@remnantsecurity.com)
