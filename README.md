# Meridian designer

The editable source is `profiles.json`. The site and watch download are generated together.

1. Enable GitHub Pages with **GitHub Actions** as the source. Push this directory to the main branch or run **Deploy designer** manually.
2. Open the published site and edit your profiles. Drafts are local to the current browser.
3. Use **Save to GitHub** on the hosted designer. Review the changes, then confirm the new revision. You can also use **Export JSON** and commit the exported `profiles.json` manually.
4. After the deployment succeeds, use **Update profiles** on a connected Meridian watch configured for this site's `meridian-update.json`. The previous deployment stays live if validation fails.

## Saving directly from GitHub Pages

The button appears on the project's GitHub Pages URL built by Actions.
For a new profile, use **+ New** or **Copy**, edit the layout and choose
**Save to GitHub**. A save commits the whole public collection, including
styles and unused artwork, to `profiles.json` on `main`.

Use the dialog's **Create a token** link. On GitHub choose **Only select repositories**,
select just this designer repository and grant **Contents → Read and write**.
Choose a short expiration. Keep the token in a password manager and paste it
only in the save dialog on your own published site. The editor uses it for one
request to GitHub, clears the input and never puts it in a draft or export.
See [GitHub's fine-grained token guide](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens).

If GitHub rejects a conflicting save, export a backup, reload the current site
and reapply your changes. The editor checks the exact file version it loaded.
After a save, follow **Check deployment** and wait for the Pages workflow to
succeed. A failed deployment leaves the commit in GitHub and the previous site live.

## Weather and wind

Select a weather or wind field and choose **Combine** to merge two separate
readings. You can also add **Weather + temperature** or **Wind speed + direction**
directly. The first size puts the icon beside the value, the second stacks them,
and the third adds a ring. Choose **Direction** to switch between an arrow,
an outline and compass letters. **Sample weather** only affects the preview.
Install the updated watch app before downloading profiles using combined fields.

## Watch styles

Select a watch style above the dial to set the default for all profiles.
Use **Edit watch style** to customize its colors, markers, hands and background.
You can keep up to six styles. To keep one profile fixed, choose a named style
under **Dial & hands**. Choose **Follow watch** to remove the pin.
On the watch, hold 12 o’clock and then hold the style name to change bracelets.
Set **Watch style** to **Auto** in the watch menu to use the published default.

Use a new, higher revision for every change, including reversions. All files and embedded artwork in this repository should be suitable for public access. Never add keys or tokens.

To build locally, use Python 3.9+ with Pillow 10+ and run `python3 build.py`. Open `public/index.html`. The generated site needs no server to edit profiles.
