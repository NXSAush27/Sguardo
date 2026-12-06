# SGUARDO
*Ciò che guardi non può muoversi. Ciò che non guardi ti raggiunge.*

Horror in prima persona **interamente fatto di caratteri**: ogni muro, filo d'erba e creatura è una nuvola di lettere
nello spazio 3D. Quando ti muovi il testo scorre, si ingrandisce e respira, a posizioni subpixel. Nessun asset esterno:
grafica, livelli e audio sono generati dal codice.

## Come si gioca
| Azione | Tasto |
|---|---|
| Muoversi | `W A S D` / frecce |
| Guardare | mouse |
| **Aprire l'occhio** (tieni premuto) | `SPAZIO` / tasto destro / `SHIFT` |
| Interagire / leggere | `E` / click sinistro / `INVIO` |
| Torcia | `F` |
| Documenti raccolti | `TAB` |
| Pausa | `ESC` |
| Schermo intero | `F11` |

**Occhio chiuso:** vedi poco, con lettere grosse. I mostri sono solo punti in cui il testo trema o l'erba va contro vento.
**Occhio aperto:** vedi nitido e, ciò che hai davanti, si ferma. Ma l'Occhio nel cielo si accorge di te: se si riempie, ti chiude.
Gioca con le **cuffie**: il suono stereo ti guida.

8 capitoli, 25 documenti, 7 pagine del registro, due finali. Durata stimata 3-5 ore, secondo quanto ti fermi a leggere.

## Avvio da sorgente
```
pip install -r requirements.txt
python main.py            # --fullscreen per lo schermo intero
```
Richiede OpenGL 3.3 e Python 3.10+. Il salvataggio automatico è in `~/.sguardo/save.json` (a inizio capitolo).

## Build per itch.io
```
pip install pyinstaller
python build.py           # crea Sguardo-<os>.zip
```
PyInstaller non compila in cross-platform: per Windows/macOS/Linux usa il workflow `.github/workflows/build.yml`
(si avvia con un tag `v*` o a mano da GitHub Actions). Vedi `ITCH_PAGE.md` per testi e impostazioni della pagina.

## Struttura
- `sguardo/render.py, shaders.py` motore: ogni glifo è un punto 3D con LOD, visibilità a raymarching, luci e post-effetti
- `sguardo/world.py, levelgen.py` geometria a glifi e generatore (stanze, porte, chiavi sempre raggiungibili)
- `sguardo/game.py` regole, IA, UI, finale · `sguardo/story.py` tutti i testi · `sguardo/chapters.py` parametri dei capitoli
- `sguardo/audio.py` sintesi sonora procedurale · `tools/` test automatici (bot che gioca tutto il gioco)
