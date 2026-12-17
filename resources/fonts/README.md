# Bundled fonts

The fonts in this folder are **not** covered by SubForge's MIT license. Each one is redistributed under its own
license, and the license file sits next to the font. All of them use open licenses (SIL OFL 1.1 or Apache 2.0),
except Ghastly Panic, a freeware font whose ReadMe explicitly allows redistribution as long as the ReadMe is included.

| Font | Scripts | License | License file |
|---|---|---|---|
| Bangers | Latin | OFL-1.1 | `english_fonts/Bangers/OFL.txt` |
| Luckiest Guy | Latin | Apache-2.0 | `english_fonts/Luckiest_Guy/LICENSE.txt` |
| Lilita One | Latin | OFL-1.1 | `english_fonts/Lilita_One/OFL.txt` |
| Bungee | Latin | OFL-1.1 | `english_fonts/Bungee-Font-Family/OFL.txt` |
| Bungee Shade | Latin | OFL-1.1 | `english_fonts/Bungee-Font-Family/OFL.txt` |
| Bungee Inline | Latin | OFL-1.1 | `english_fonts/Bungee-Font-Family/OFL.txt` |
| Roboto | Latin | Apache-2.0 | `english_fonts/Roboto/LICENSE.txt` |
| Roboto Black | Latin | Apache-2.0 | `english_fonts/Roboto/LICENSE.txt` |
| Space Mono | Latin | OFL-1.1 | `english_fonts/Space_Mono/OFL.txt` |
| Merienda | Latin | OFL-1.1 | `english_fonts/Merienda/OFL.txt` |
| Shrikhand | Latin | OFL-1.1 | `english_fonts/shrikhand/SIL Open Font License.txt` |
| Monoton | Latin | OFL-1.1 | `english_fonts/Monoton/OFL.txt` |
| Dune Rise | Latin | OFL-1.1 | `english_fonts/Dune-Rise/License.txt` |
| Muska | Latin | OFL-1.1 | `english_fonts/Muska/License.txt` |
| Ghastly Panic | Latin | Freeware (redistribution allowed with its ReadMe) | `english_fonts/ghastly-panic/Ghastly_Panic_Font_Info_and_ReadMe.txt` |
| Nautilus Pompilius | Latin | OFL-1.1 | `english_fonts/nautilus-pompilius/SIL Open Font License.txt` |
| Indie Flower | Latin | OFL-1.1 | `english_fonts/Indie_Flower/OFL.txt` |
| Mukta | Latin + देवनागरी | OFL-1.1 | `devanagari_fonts/Mukta/OFL.txt` |
| Hind | Latin + देवनागरी | OFL-1.1 | `devanagari_fonts/Hind/OFL.txt` |
| Poppins | Latin + देवनागरी | OFL-1.1 | `devanagari_fonts/Poppins/OFL.txt` |
| Noto Sans Devanagari | देवनागरी | OFL-1.1 | `devanagari_fonts/Noto Sans Devanagari/OFL.txt` |
| Kalam | Latin + देवनागरी | OFL-1.1 | `english_fonts/Kalam/OFL.txt` |
| Yatra One | Latin + देवनागरी | OFL-1.1 | `devanagari_fonts/Yatra One/OFL.txt` |
| Rozha One | Latin + देवनागरी | OFL-1.1 | `devanagari_fonts/Rozha One/OFL.txt` |
| Khand | Latin + देवनागरी | OFL-1.1 | `devanagari_fonts/Khand/OFL.txt` |
| Rajdhani | Latin + देवनागरी | OFL-1.1 | `devanagari_fonts/Rajdhani/OFL.txt` |
| Biryani | Latin + देवनागरी | OFL-1.1 | `devanagari_fonts/Biryani/OFL.txt` |
| Martel | Latin + देवनागरी | OFL-1.1 | `devanagari_fonts/Martel/OFL.txt` |
| Laila | Latin + देवनागरी | OFL-1.1 | `devanagari_fonts/Laila/OFL.txt` |
| Sarpanch | Latin + देवनागरी | OFL-1.1 | `devanagari_fonts/Sarpanch/OFL.txt` |
| Amita | Latin + देवनागरी | OFL-1.1 | `devanagari_fonts/Amita/OFL.txt` |
| Tiro Devanagari Hindi | Latin + देवनागरी | OFL-1.1 | `devanagari_fonts/Tiro Devanagari Hindi/OFL.txt` |
| Montserrat Black | Latin | OFL-1.1 | `english_fonts/Montserrat/OFL.txt` |
| Montserrat ExtraBold | Latin | OFL-1.1 | `english_fonts/Montserrat/OFL.txt` |
| Inter | Latin | OFL-1.1 | `english_fonts/Inter/OFL.txt` |
| Bebas Neue | Latin | OFL-1.1 | `english_fonts/Bebas Neue/OFL.txt` |
| Anton | Latin | OFL-1.1 | `english_fonts/Anton/OFL.txt` |
| Permanent Marker | Latin | Apache-2.0 | `english_fonts/Permanent Marker/LICENSE.txt` |
| Press Start 2P | Latin | OFL-1.1 | `english_fonts/Press Start 2P/OFL.txt` |
| Pacifico | Latin | OFL-1.1 | `english_fonts/Pacifico/OFL.txt` |
| Teko | Latin + देवनागरी | OFL-1.1 | `devanagari_fonts/Teko/OFL.txt` |
| Baloo 2 | Latin + देवनागरी | OFL-1.1 | `devanagari_fonts/Baloo 2/OFL.txt` |
| Creepster | Latin | OFL-1.1 | `english_fonts/Creepster/OFL.txt` |
| Lobster | Latin | OFL-1.1 | `english_fonts/Lobster/OFL.txt` |
| VT323 | Latin | OFL-1.1 | `english_fonts/VT323/OFL.txt` |

Montserrat, Inter, Teko and Baloo 2 are static instances cut from the official variable fonts with
`fontTools.varLib.instancer` (allowed by the SIL OFL; the font names are unchanged).

At render time SubForge writes a temporary copy of the chosen font with a private family name, so libass can't
substitute a system font. These copies are never distributed.

## Local-only fonts

`fonts.json` also lists 18 fonts with `"bundled": false`: Komika Axis, Pricedown, Ostrich Sans, Heavy Heap, Super Rugged, Neuropol, HACKED, Nexa Rust, Halfomania, Motley Forces, Black Rose, Abstract Groovy, Alloy Ink, Blenda Script, Brusher, Learning Curve, Quentin, Marola. They are free to use
but their licenses don't allow redistribution, so they are excluded from git and Docker builds. If you have
them, place them at the paths given in `fonts.json` and they show up in the font list. Otherwise they are skipped.
