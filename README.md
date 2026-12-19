# Meridian designer

The editable source is `profiles.json`. The site and watch download are generated together.

1. Enable GitHub Pages with **GitHub Actions** as the source. Push this directory to the main branch or run **Deploy designer** manually.
2. Open the published site and edit your profiles. Drafts are local to the current browser.
3. Export the entire configuration. Replace `profiles.json` in the repository and commit. Check the revision and the diff if another edit landed in the meantime.
4. After the deployment succeeds, use **Update profiles** on a connected Meridian watch configured for this site's `meridian-update.json`. The previous deployment stays live if validation fails.

Select a watch style above the dial to set the default for all profiles.
Use **Edit watch style** to customize its colors, markers, hands and background.
You can keep up to six styles. To keep one profile fixed, choose a named style
under **Dial & hands**. Choose **Follow watch** to remove the pin.
On the watch, hold 12 o’clock and then hold the style name to change bracelets.
Set **Watch style** to **Auto** in the watch menu to use the published default.

Use a new, higher revision for every change, including reversions. All files and embedded artwork in this repository should be suitable for public access. Never add keys or tokens.

To build locally, use Python 3.9+ with Pillow 10+ and run `python3 build.py`. Open `public/index.html`. The generated site needs no server to edit profiles.
