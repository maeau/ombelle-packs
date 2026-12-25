# Ombelle pack gallery

App packs shared by the community for Ombelle, a shortcut wheel for Windows. The app reads this repository and installs a pack in one click.

## Share a pack
1. In Ombelle, open your pack (App packs) and click **Export…**.
2. Fill in the [Share a pack](https://github.com/maeau/ombelle-packs/issues/new?template=share-a-pack.yml) form (free GitHub account) and drop the file in it.
3. A bot checks the pack. If it follows the rules, it's published right away; otherwise the bot tells you why. Up to 3 packs per person per day. Ombelle can remove a pack at any time.

## Update or remove your pack
In Ombelle, open the gallery and click the pencil on your pack. The form opens with the right ID. The bot checks that you use the GitHub account that published the pack, then applies your request.

## Rules
- Only shortcuts, short texts, built-in actions and subfolders. **Packs that launch programs are never accepted.**
- No images or file paths.
- One pack per app and use, with a clear name and a short description.
- Follow the [content rules](CONTENT-RULES.md): nothing hateful, sexual, illegal or misleading.

## Report a pack
In Ombelle, open the pack's preview in the gallery and click **Report this pack**. The [content rules](CONTENT-RULES.md) say what isn't allowed.

## Color
`color` in the pack file (like `#F5792A`) tints the app's wheel. Ombelle writes it on export: the color chosen by the author, or the one detected from the app's icon.

## Icons
A pack can have an icon in `packs/meta.json` (`icon`): a color, plus either a 24×24 SVG path (only from [Simple Icons](https://simpleicons.org), CC0 license) or 1 to 3 initials. Without one, the pack gets a badge with its color and initials. Trademarks belong to their owners. The GIMP icon is Wilber, the GIMP mascot by Aryeom Han ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)), in the one-color version from Simple Icons; this version stays under the same license. If the app is installed on the PC, Ombelle shows its real icon.

## Add a pack (maintainers)
1. Put the file in `packs/<id>.json` (lowercase letters, digits and dashes).
2. Add its author and description to `packs/meta.json`. `descriptionFr` is optional and shown when Ombelle is in French.
3. Run `python tools/make-index.py`. It computes the SHA-256 of each pack (the app rejects a pack that doesn't match) and rejects packs that break the rules.
4. Commit `index.json` with the pack.

## Remove a reported pack (maintainers)
Open **Actions**, **Remove a reported pack**, then **Run workflow**. Paste the pack ID written in the report, and tick the box to block its author too. `blocked.json` lists the blocked GitHub account numbers: delete a number to unblock it.
