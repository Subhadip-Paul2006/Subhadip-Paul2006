# Builder’s Village · Art & Motion

[← Back to Town Hall](../README.md)

This is an independent developer profile, not a game or an official Supercell site. The art is made from original AI-generated 3D-style renders, not extracted game assets or executable 3D models. No game login, trademark graphic, downloaded sprite, or Clash of Clans API credentials are needed.

## References and design decisions

| Reference | What it informed |
| --- | --- |
| [InnoFusion](https://www.innofusion.tech/) | Dark cinematic hero, gold title hierarchy, one featured troop per card, and a league-style showcase. |
| [Clash of Clans Army reference](https://clashofclans.fandom.com/wiki/Army) and [official troop list](https://support.supercell.com/clash-of-clans/en/articles/squads.html) | Unit roles, vocabulary, and distinctions between troops. |
| User-provided Town Hall reference image | A 45-degree isometric view, stepped blue-stone massing, bright gold trim, and layered approach walls. |
| [Supercell Fan Content Policy](https://supercell.com/en/fan-content-policy/) | No extracted, copied, or modified game assets in the repo. |

The supplied Figma Community links were design references only, not licensed asset sources. The actual art files in this repository are original. The town hall has slow parallax and drifting embers, troops move on skill tracks or hover on project cards, and the armory uses wall, eagle, air-defense, storage, and workshop renders. Each WebP animation has a separately generated still fallback.

## Rebuild the cards

On Linux with Python 3, Pillow and DejaVu fonts:

```sh
python -m pip install Pillow
python scripts/build-village-art.py
```

Inputs: [Town Hall scene and troop/prop atlases](../assets/village3d/source/). The renderer composes loops, static alternatives, labels, portraits, and crests from the checked-in scene sheets. The animated images themselves are static site assets and require no JavaScript inside the README.
