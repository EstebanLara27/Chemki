# Chemki


<picture>
  <source
    media="(prefers-color-scheme: dark)"
    srcset="Logo/ChemkiLogoDark.png">
  <img
    src="Logo/ChemkiLogoLight.png"
    alt="Chemki"
    width="400">
</picture>

<p>&nbsp;</p>


Draw and review chemical structures and reactions in Anki, using the
[ReShiki](https://github.com/Ameyanagi/ReShiki) editor.

- **Chemki - Build:** draw your answer on the card, then compare it yourself.
- **Chemki - Name:** recall the name of a structure or reaction.
- Fields accept SMILES, reaction SMILES, InChI or ReShiki (`.rsk`) drawings.
- Everything is stored as plain text.
- Imports `.rsk`, `.cdx`, `.cdxml`, `.mol` and `.rxn` files into card fields.
- Share decks as CSV or `.apkg` files (whoever imports them needs Chemki too).
- Draw with ReShiki's tools, including keyboard drawing and copy and paste.
- English and Spanish (ReShiki's interface is English only for now).

## Showcases

### Recalling reagents, products, catalysts and conditions

<!-- ![Reaction cards](docs/reactions.gif) -->

### Recalling compound names from structures

<!-- ![Naming cards](docs/names.gif) -->

## Installation

In Anki, open Tools → Add-ons → Get Add-ons, enter the code `1510209015`
and restart Anki. ReShiki is included. Or download `chemki.ankiaddon`, and load in 
Tools → Add-ons → Install from file.

## Requirements

Anki desktop (developed with 25.09.2). Drawing needs WebGL2 or WebGPU.
Tested on Linux Mint 22.3 and Windows 11; macOS is not tested yet.
AnkiMobile, AnkiDroid and AnkiWeb do not run add-ons, so structures are not drawn there.

## Development

The scripts are written for Linux and need Node.js and `zip`. From the repository folder:

    npm install --prefix .deps --save-exact \
      @ameyanagi/reshiki@0.19.0 @ameyanagi/reshiki-headless@0.19.0
    ./install.sh   # into your own Anki; restart Anki afterwards
    ./build.sh     # creates chemki.ankiaddon for AnkiWeb

## License

Chemki is licensed under AGPL-3.0 (see `LICENSE`). ReShiki is MIT or Apache-2.0;
its license files are included in the built package.