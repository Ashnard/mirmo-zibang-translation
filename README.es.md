# Mirmo Zibang! Batalla de Orbes - Traducción al español latino (Game Boy Advance)

[English](README.md) | **Español**

Traducción no oficial al español latinoamericano de *Wagamama Fairy Mirumo de Pon! Taisen Mahoudama*
(わがまま☆フェアリー ミルモでポン! 対戦まほうだま, Konami, 2003).
La historia, los tutoriales, los objetos, los menús, los créditos y los textos dibujados como gráficos están en español, incluido el logo del título.

**Versión 1.0-rc2** (versión candidata) - [descargar el parche](https://github.com/Ashnard/mirmo-zibang-translation/releases)

## Capturas

| ![Pantalla de título: Mirmo Zibang! Batalla de Orbes](screenshots/es/title.png) | ![Menú Elige el Modo](screenshots/es/mode.png) | ![Elige Personaje](screenshots/es/character.png) |
|---|---|---|
| ![Mirmo se encuentra con Gavin en la Pradera Dorada](screenshots/es/meadow.png) | ![Kaede: ¡Azumi! ¡¿Qué le estás haciendo a Setsu?!](screenshots/es/azumi.png) | ![Pandilla Warumo: ¿Cómo podremos vencer al malvado de Mirmo...?](screenshots/es/gang.png) |
| ![Yashichi, Sasuke y Hanzo en el Cielomar](screenshots/es/skysea.png) | ![Ronda 1: Mirmo contra Kaede](screenshots/es/versus.png) | ![Batalla de Orbes Mágicos](screenshots/es/battle.png) |
| ![Letreros PIERDE y GANA al terminar una batalla](screenshots/es/result.png) | ![Tutorial: ¡Uy! ¡Qué desastre!](screenshots/es/tutorial.png) | ![Menú de opciones](screenshots/es/options.png) |

## Cómo aplicar el parche

Necesitas tu propia copia de la ROM japonesa. Aquí no se incluye ninguna ROM.

1. Descarga `mirmo_zibang_es_v1.0-rc2.bps` de la [página de descargas](https://github.com/Ashnard/mirmo-zibang-translation/releases).
2. Abre un programa para parches BPS: [RomPatcher.js](https://www.marcrobledo.com/RomPatcher.js/) funciona en el navegador,
   o usa [Floating IPS (Flips)](https://github.com/Alcaro/Flips) en tu computadora.
3. Elige tu ROM japonesa como archivo original y el archivo `.bps` como parche.
4. Aplica el parche y guarda el resultado como un archivo `.gba` nuevo.
5. Abre el archivo nuevo en un emulador de Game Boy Advance.

Si el programa avisa que la suma de verificación no coincide, tu ROM no es la versión japonesa limpia. Compárala con estos valores:

| | Original japonesa | Con el parche v1.0-rc2 |
|---|---|---|
| Tamaño | 8,388,608 bytes | 8,388,608 bytes |
| CRC32 | `F5DA0DCC` | `1FB3F369` |
| SHA-1 | `dc226a1156744edc55e7f261b250b933056471da` | `4a018493f10c250fa8a4b64986a444511c4f7461` |

Empieza una partida nueva o usa un guardado normal del juego. No uses estados guardados del emulador hechos con otra versión.
Para actualizar, aplica el parche otra vez a la ROM japonesa original, no a una que ya tenga un parche.

## Notas de traducción

El título y los nombres siguen el doblaje mexicano de la serie, *Mirmo Zibang!*, según
[Doblaje Wiki](https://doblaje.fandom.com/es/wiki/Mirmo_Zibang) y
[Wikipedia](https://es.wikipedia.org/wiki/Wagamama_Fairy_Mirmo_de_Pon!):

- A diferencia de la versión estadounidense, se conservan nombres como Kaede, Setsu, Kaoru, Rirumu, Murumo, Yashichi y Sasuke.
- El texto usa un español latinoamericano neutro, con "tú" y "ustedes".
- El juego nunca salió en español, así que términos como "Orbes Mágicos", "Cielomar" o "Pradera Dorada" son de esta traducción.
- Los juegos de palabras se adaptaron para que funcionen en español.
- Las voces siguen en japonés.

## Limitaciones conocidas

- Se revisaron las escenas, los menús y varias batallas en un emulador, pero nadie ha jugado todavía el juego completo en español.
- No se ha probado en una consola real.
- El juego por cable necesita dos consolas y no se ha probado.

Si encuentras un error, abre un issue con una captura de pantalla.

## Compilar desde el código

Necesitas Python 3 con `numpy`. Pon tu ROM japonesa en esta carpeta como `mirmo.gba` y ejecuta:

```sh
python tools/build.py mirmo.gba -l es    # guarda la ROM y el parche en build/
```

El texto en español está en `script/es/`. Los demás archivos se explican en las [notas técnicas](docs/technical.md) (en inglés).

## Créditos

- **Juego original:** Konami y Konami Computer Entertainment Studios
- **Serie original:** Hiromu Shinozuka
- **Parche de traducción al español:** [Ashnard](https://github.com/Ashnard)

Este es un proyecto de fans, sin relación con Konami ni con los demás titulares de los derechos.
Por favor, no compartas ROMs con el parche aplicado.

### Licencia

Las herramientas y la traducción están bajo la [licencia MIT](LICENSE).
El juego, sus personajes y su arte original pertenecen a sus respectivos dueños y no están cubiertos por ella.

### Aviso sobre IA

<sub>La traducción, el código y los textos gráficos de este parche se hicieron con mucha ayuda de IA (Claude, de Anthropic), y no los ha revisado un traductor profesional. Puede haber errores, y las correcciones son bienvenidas.</sub>
