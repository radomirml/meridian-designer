# Meridian designer

The editable source is `profiles.json`. The site and watch download are generated together.

1. Enable GitHub Pages with **GitHub Actions** as the source. Push this directory to the main branch or run **Deploy designer** manually.
2. Open the published site and edit your profiles. Drafts are local to the current browser.
3. Use **Save to GitHub** on the hosted designer. Review the changes, then confirm the new revision. You can also use **Export JSON** and commit the exported `profiles.json` manually.
4. After the deployment succeeds, use **Update profiles** on a connected Meridian watch configured for this site's `meridian-v3.json`. The previous deployment stays live if validation fails.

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

## Digital clocks and sun rings

Revision 6 adds **Digital**, **Photographer** and **Solar Analog** after the
original profiles. They are available in watch settings. To add one to the
six-name quick picker, unstar an existing favorite first. Install the updated
Meridian watch app over USB once before downloading these profiles. Older
builds reject the extended settings and keep the previous collection.

**Outdoors+** keeps Photographer's digital clock and 24-hour sun ring. The
date, current conditions, temperature and wind sit above the clock. Heart
rate and steps sit directly below it, with notifications and battery on the
bottom row. The ring shows light changes without separate sunrise or golden
hour labels. The six quick picks are unchanged.

Choose **Copy** on Photographer to experiment. Under **Time & light** choose
Analog, Digital or Hybrid. Digital centers a horizontal clock and hides the
hands, hub and dividers. Hybrid places a stacked clock to the right of the
hands. Analog removes the digital fields. Use **Undo** to recover a prior
placement. **Select clock** opens the type controls. Drag the clock like any
other field. Choose Classic, Bold, Sport or Outline, size, colors, seconds and
12/24-hour formatting. The separator color also applies to seconds. A full
six-digit row caps XL at Large. Always-on display settings stay independent.

**Hour markers** offers **24-hour with ticks** and **24-hour labels only**.
Both show a number every three hours. The first adds a short tick at each
intervening hour. Auto uses the ticks with a sun ring. Without a ring it hides
markers in digital mode and uses classic markers otherwise. The minute marker
override only affects classic markers. The ring
runs clockwise from midnight at the bottom, through 06 on the left, noon at
the top and 18 on the right. Two ticks mark sunrise and sunset. The dot or
line indicates local clock time. The separate azimuth field shows direction
clockwise from true north.

- **Daylight** distinguishes day and night at sunrise and sunset.
- **Photography** highlights golden hour (−4° to +6°) and blue hour
  (−6° to −4°), with nautical and astronomical twilight before night at −18°.
- **Astronomical** separates civil, nautical and astronomical twilight at
  −6°, −12° and −18°. Sunrise and sunset use −0.833°.

Use **Field placement** to add the current or next photo light and photo
countdown together. Before a window they show when it starts. During a window
they show time remaining. Current light phase, next phase, phase time left,
the current or next golden window, elevation, azimuth and time until sunset
also work without a ring. Add a battery, step goal or day progress bar and
use the size buttons to set its length. **Progress bars** adjusts all bars
in that profile, including color, track, height and segmentation.

Choose a case size and drag the full-day slider. Solar fields and rings
enable the date, location and jump buttons. Named cities use their local time
zone. For a custom location, set longitude positive east and enter the UTC
offset in hours for the selected date, including daylight saving. The first
occurrence of a repeated hour is used. Sample coordinates and time controls
are never exported. Text and readings are approximate.

The watch uses an available activity fix of usable or better quality and
otherwise the cached Garmin weather location. It never starts GPS. The latter
location may be stale or set to a different city. Times use the watch time
zone. The ring goes neutral without a location. Unavailable events show dashes,
including on polar days. These are geometric estimates for a level horizon.
Terrain, cloud and atmospheric conditions affect the light you see.

## Artwork library

Open **Artwork** to see thumbnails and the fields and backgrounds using each one.
The library includes twelve subtle line backgrounds for dark dials. Select
**Background** to apply one to the current profile, or click a filename to
download the original 454 × 454 PNG. Unused backgrounds stay in the library
and take no space on the watch.

Upload a PNG, then choose **Save to GitHub** to keep it in the public library.
The editable file can hold up to 8 MB, including unused seasonal artwork.
Pom and Reindeer work like any other uploaded PNG. **Replace** changes
the picture in every placement while keeping the layout.

Install a connected build supporting format 3 once. Only the image IDs used
by profiles or styles appear in the 12,000-byte layout download. The watch
fetches new pictures from `watch-art/` and reuses matching installed or cached
copies. The Artwork meter estimates the 48 KiB packed image budget for one
revision. It counts duplicate PNGs once and excludes unused uploads. Wireless
copies fit within 128 × 128 pixels with 15 colors and transparency. USB builds
use the original PNGs referenced at build time.

- **Add field** places a copy in the current layout. You can also choose the
  image as a dial or style background.
- **Remove** clears one placement. **Keep in library** clears all placements
  of an upload and keeps its PNG available for another season.
- **Delete** removes the upload and all its uses from the draft. Review the
  listed uses before confirming. **Undo** restores them together.

After editing, save the collection and wait for deployment before updating
the watch. Deleting a PNG from the current collection leaves earlier Git
commits intact.

## Weather and wind

Select a weather or wind field and choose **Combine** to merge two separate
readings. You can also add **Weather + temperature** or **Wind speed + direction**
directly. The first size puts the icon beside the value, the second stacks them,
and the third adds a ring. Choose **Direction** to switch between an arrow,
an outline and compass letters. **Sample weather** only affects the preview.
Install the updated watch app before downloading profiles using combined fields.

**Hourly forecast** shows the next available prediction within 60 minutes
with its local 24-hour time, sky icon and temperature. Missing predictions
show `--:-- ? --`. Use **Sample forecast** to change the preview independently
of current conditions. Install a watch build with hourly forecast support
over USB once before downloading a profile that uses this field.

## Watch styles

Select a watch style above the dial to set the default for all profiles.
Use **Edit watch style** to customize its colors, markers, hands and background.
You can keep up to six styles. To keep one profile fixed, choose a named style
under **Dial & hands**. Choose **Follow watch** to remove the pin.
On the watch, hold 12 o’clock and then hold the style name to change bracelets.
Set **Watch style** to **Auto** in the watch menu to use the published default.

Use a new, higher revision for every change, including reversions. All files and embedded artwork in this repository should be suitable for public access. Never add keys or tokens.

To build locally, use Python 3.9+ with Pillow 10+ and run `python3 build.py`. Open `public/index.html`. The generated site needs no server to edit profiles.

Classic, Bold and Outline digit atlases derive from Liberation Sans under the SIL Open Font License. See [FONT-LICENSE.txt](FONT-LICENSE.txt).
