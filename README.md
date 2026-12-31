# Chemki

Draw and review chemical structures and reactions in Anki, using the
[ReShiki](https://github.com/Ameyanagi/ReShiki) editor.

- **Chemki - Build:** draw your answer on the card, then compare it yourself.
- **Chemki - Name:** recall the name of a structure or reaction.
- Fields accept SMILES, reaction SMILES, InChI or ReShiki (`.rsk`) drawings.
- Imports `.rsk`, `.cdx`, `.cdxml`, `.mol` and `.rxn` files.
- English and Spanish (the ReShiki editor itself is in English).

## Requirements

Anki desktop. Developed with Anki 25.09.2 on Linux. Drawing needs WebGL2 or WebGPU.
AnkiMobile, AnkiDroid and AnkiWeb do not run add-ons, so structures are not drawn there.

If the editor reports no WebGL2 or WebGPU on Linux, start Anki with:

    QTWEBENGINE_CHROMIUM_FLAGS="--ignore-gpu-blocklist --enable-unsafe-swiftshader" anki

## Development

Needs Node.js. Download ReShiki once, then install or package the add-on:

    npm install --prefix ~/Rxnki/web --save-exact \
      @ameyanagi/reshiki@0.19.0 @ameyanagi/reshiki-headless@0.19.0
    ./install.sh ~/Rxnki/web   # into your own Anki; restart Anki afterwards
    ./build.sh ~/Rxnki/web     # chemki.ankiaddon for AnkiWeb

## License

Chemki is licensed under AGPL-3.0 (see `LICENSE`). ReShiki is MIT or Apache-2.0;
its license files are included in the built package.
