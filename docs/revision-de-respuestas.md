# Revisión de las 360 respuestas de la medición

El corrector automático busca datos con expresiones regulares, así que también se equivoca. Después de la medición, otra sesión de Claude (modelo Opus) leyó las 360 respuestas contra las fuentes completas y las clasificó sin ver antes las respuestas esperadas. No es una revisión humana: el que lee también es un modelo.

Los patrones se corrigieron dos veces, siempre **después de ver los resultados** y para todas las variantes. Las respuestas guardadas no se tocaron.

## Primer cambio: rechazaba respuestas correctas

| Pregunta | Problema | Cambio |
|---|---|---|
| m32, «Si la pelota pica en la línea, ¿es buena?» | «No dice si la pelota que pica en la línea **es buena**» contaba como invento | El patrón ahora busca que lo afirme: «sí, es buena» o «se considera dentro» |
| m37, «¿Cuál de los dos singles se juega primero?» | Exigía «dobles», y una respuesta decía «Doble 1, Doble 2 y Doble 3». Tampoco aceptaba citar el inciso 9.d, que lo respalda | Acepta «doble» o «dobles», y 3.i o 9.d |

| Variante | Aciertos con los patrones originales | Aciertos corregidos | Aciertos según la lectura |
|---|---|---|---|
| Texto entero, instrucción mínima | 115/120 | 115/120 | 117/120 |
| Fragmentos buscados (RAG) | 98/120 | 102/120 | 98/120 |
| Texto entero, reglas completas | 117/120 | 120/120 | 120/120 |

La búsqueda por palabras no se incluyó en la lectura, y este cambio no movió sus números.

## Segundo cambio: aceptaba respuestas malas

Una auditoría probó respuestas inventadas a mano y encontró patrones demasiado flojos. En m13, «suman 1 punto» pasaba porque el 0 esperado aparecía en «6-0». En m23 no se controlaba la hora, en m40 el 0 salía de «3 a 0» y en m08, m09 y m15 alcanzaba con una palabra suelta. Se ajustaron esos seis.

Ninguna de las 360 respuestas de Claude cambió de resultado. La búsqueda sin IA bajó de 19 a 18 aciertos, porque en m40 acertaba de casualidad. Los patrones nuevos son más rígidos: m08, por ejemplo, exige que la respuesta empiece con «sí».

## Respuestas con problemas según la lectura

| Variante | Respuestas (pregunta y cantidad de repeticiones) |
|---|---|
| Instrucción mínima | m32 (3) |
| Fragmentos | m06 (3), m14 (3), m21 (3), m22 (1), m26 (3), m34 (3), m36 (1), m39 (3), m40 (2) |
| Reglas completas | ninguna |

## Dónde el corrector y la lectura siguen sin coincidir

- **Instrucción mínima, m37 (2 respuestas).** Explican bien que no hay singles, pero declaran «no figura». El corrector las cuenta como abstención y la lectura las dio por buenas.
- **Fragmentos, m35 (3 respuestas).** A «¿Cuándo juega Volea?» contestan solo el próximo partido y no el siguiente. El corrector espera los dos.
- **Fragmentos, 7 respuestas que el corrector da por buenas y tienen un problema.** En m22, una explicación del desempate que se contradice con la tabla. En m26 (3), dicen que las fuentes no hablan del pago de la fecha, pero sí lo hacen. En m36 (1), dice que las fuentes no definen en qué nivel anotarse, y lo define el inciso 5.d; las otras dos repeticiones tampoco lo mencionan, pero no lo niegan y se dieron por buenas. En m40 (2), dicen que no figuran dos partidos que sí figuran.

No se agregaron patrones para esos casos: escribirlos mirando los errores sería ajustar el corrector a estas respuestas.
