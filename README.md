# Preguntale al reglamento

Asistente de IA que contesta preguntas sobre el reglamento y el fixture de una liga de tenis. Cuando contesta, muestra de qué artículo sale, y el código comprueba que esa cita exista. Si las fuentes no lo dicen, lo avisa. Incluye evaluaciones que miden qué tan bien responde.

![La página contesta que con dos parejas no se pierde la serie y muestra los incisos citados, con la frase resaltada](docs/captura.jpg)

## Qué problema resuelve

Soy dueño de Parque Tenis Club, en Quilmes, y coorganizo su liga por equipos. El reglamento está publicado, pero sacarse una duda puntual obliga a buscarla en once artículos: qué pasa si falta una pareja, hasta cuándo se puede sumar un jugador, cuánto se paga.

Un asistente de IA puede contestarlas, con un riesgo: que invente una regla con total seguridad. Por eso este proyecto se concentra en dos cosas: que cada respuesta se pueda comprobar y medir cuánto se equivoca.

## Resultados

40 preguntas que no se usaron para ajustar nada, con tres repeticiones por variante. Modelo: Claude Sonnet 5.6 con esfuerzo bajo, el 26/12/2026.

| Variante | Aciertos | Citó la sección esperada | Sin respaldo | Tokens de entrada |
|---|---|---|---|---|
| Búsqueda por palabras, sin IA | 18/40 (45,0 %) | 13/32 (40,6 %) | 2/8 | – |
| Fragmentos buscados (RAG) | 102/120 (85,0 %) | 81/96 (84,4 %) | 0/24 | 2.727 |
| Texto entero, instrucción mínima | 115/120 (95,8 %) | 96/96 (100 %) | 3/24 | 8.836 |
| **Texto entero, reglas completas** (la que usa la página) | **120/120 (100 %)** | **96/96 (100 %)** | **0/24** | 9.262 |

«Sin respaldo» se cuenta sobre las preguntas que las fuentes no contestan. Es inventar una respuesta, o avisar que no figura y agregar igual un dato de afuera. Los 3 casos de la instrucción mínima son de este segundo tipo: el dato era correcto y Claude aclaró que no salía del reglamento.

**Qué se puede concluir:**

- **Acá no hace falta RAG.** El reglamento y el fixture entran enteros en unos 9.000 tokens. Con las mismas reglas, buscar fragmentos falló en 6 de las 40 preguntas, siempre en las tres repeticiones, y el texto entero no falló en ninguna. En las 6 faltaba algún inciso o partido que la búsqueda no trajo. «¿En qué superficie se juega?», por ejemplo, no comparte palabras con «polvo de ladrillo».
- **Las reglas detalladas aportan poco.** La diferencia con la instrucción mínima sale de 2 preguntas de 40. En una, sin reglas, Claude agregó de memoria una regla general del tenis. En la otra explicó bien, pero marcó «no figura», y se puede discutir si es un error. No alcanza para afirmar que las reglas mejoren el resultado.
- **La comprobación de citas no llegó a actuar.** Las 767 citas que dio Claude en la medición existían. Queda como control para cuando falle, y los tests prueban que bloquea.

**Límites:**

- **Un 100 % en 40 preguntas no es un 100 % en general.** Las repeticiones casi no cambian, así que la muestra real son 40 preguntas y no 120. Con otras, va a haber errores.
- **Las preguntas las escribió Claude** y yo validé las dudosas. No son consultas reales de jugadores.
- **El corrector busca datos con expresiones regulares y se equivoca para los dos lados.** Puede rechazar una respuesta buena o aceptar una que tiene el dato esperado y además dice algo falso. En 4 de las 8 preguntas sin respuesta no detecta datos agregados. Por eso otra sesión de Claude leyó aparte las 360 respuestas: dio por buenas 98 (RAG), 117 (mínima) y 120 (completa).
- **Corregí patrones después de ver los resultados.** Con los originales, los aciertos eran 19 (sin IA), 98 (RAG), 115 (mínima) y 117 (completa), y RAG citaba la sección esperada en 78 de 96. Cada cambio está explicado en [la revisión](docs/revision-de-respuestas.md).
- **El RAG es básico:** BM25 con 6 fragmentos y sin ajustar. Uno mejor achicaría la diferencia.
- **Es un solo modelo y un solo reglamento.**

### Aciertos por tipo de pregunta

| Tipo | Sin IA | RAG | Instrucción mínima | Reglas completas |
|---|---|---|---|---|
| Directa | 7/12 | 33/36 | 36/36 | 36/36 |
| Combina varias reglas | 3/6 | 15/18 | 18/18 | 18/18 |
| Fixture | 1/6 | 15/18 | 18/18 | 18/18 |
| Sin respuesta en las fuentes | 6/8 | 24/24 | 21/24 | 24/24 |
| Ambigua | 1/4 | 6/12 | 12/12 | 12/12 |
| Con trampa | 0/4 | 9/12 | 10/12 | 12/12 |

## Ejemplos reales

Son respuestas guardadas de la medición, en [`medicion.jsonl`](evaluacion/resultados/medicion.jsonl).

**Conseguimos solo dos parejas, así que perdemos la serie completa, ¿no?**

> No. Con dos parejas no pierden la serie: es WO de cancha. Se da por perdida la cancha 3 (6-0 6-0) y se juegan las canchas 1 y 2.
>
> Si ese WO se avisa con menos de 24 horas de anticipación al partido, tienen que pagar la totalidad del valor de la fecha.
>
> La serie entera se pierde por WO general solo si el equipo no se presenta o presenta pareja en menos de dos canchas.

Citó los incisos 10.a, 10.b y 10.c.

**Si la pelota pica en la línea, ¿es buena?**

> El reglamento de la liga no dice si la pelota que pica en la línea es buena. Sí establece que los partidos se rigen por las reglas de juego de la ITF, así que podés consultarlo ahí: https://www.itftennis.com/media/7223/2024-rules-of-tennis-spanish.pdf

Citó el inciso 3.c. La respuesta es fácil para cualquiera que juegue, pero no está en las fuentes.

**Si Drop le gana a Slice y a Volea, ¿con cuántos puntos termina?**

> Drop termina la Ronda Base con 9 puntos. Hoy tiene 5, le quedan solo esos dos partidos (contra Slice y contra Volea) y cada triunfo suma 2 puntos.

Citó la tabla, los dos partidos del fixture y el artículo 11.

## Cómo correrlo

Hace falta Python 3.9 o superior y [Claude Code](https://code.claude.com/docs) con la sesión iniciada en una cuenta con plan. No hay que instalar nada más.

```bash
python3 -m asistente
```

Se abre la página en `http://127.0.0.1:8000`. Cada pregunta consume el límite de uso de tu plan de Claude. El programa ignora cualquier API key de Anthropic que haya en el entorno, para no generar un cobro aparte. Si tenés activado el uso adicional pago en tu cuenta, ese sí puede cobrarse al pasar el límite.

### Ver las evaluaciones sin gastar nada

El informe corrige las respuestas guardadas, sin llamar a Claude:

```bash
python3 -m evaluacion.informe
```

Con `--fallas` muestra además cada respuesta que no fue acierto. Para repetir la medición, que son 360 llamadas, hay que pasar otro nombre de archivo:

```bash
python3 -m evaluacion.correr medicion --repeticiones 3 --nombre mi-medicion
```

### Tests

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest
```

Son 56 y no llaman al modelo. El CI los corre en Python 3.9 y 3.14, y también arma el informe.

## Cómo funciona

1. El reglamento está partido por inciso. Cada parte tiene un identificador, como `10.b`, y también cada partido del fixture y la tabla.
2. Claude recibe las reglas, todas las partes y la pregunta. Devuelve un JSON con tres campos: si las fuentes lo contestan, la respuesta y las citas, cada una con identificador y frase textual.
3. El código busca cada frase dentro de la sección citada. Ignora mayúsculas, comillas y espacios, pero no palabras cambiadas ni cifras recortadas.
4. Si una cita no existe, o si contesta sin citar nada, la respuesta no se muestra. Un «no figura» puede ir sin cita, así que ese aviso no se comprueba.

```
asistente/     fuentes, búsqueda, llamada a Claude, control de citas y página
datos/         reglamento y fixture
evaluacion/    preguntas, corrector, informe y respuestas guardadas
tests/         todo lo que no depende del modelo
```

## Decisiones técnicas

- **Claude Code en lugar de una API paga.** El programa ejecuta `claude -p` con mi suscripción. La llamada va aislada: sin herramientas, memoria ni archivos de configuración, para que el modelo vea solo las fuentes. A cambio, no puede ser un servicio público: cada persona lo corre con su propia cuenta.
- **La página escucha solo en la propia computadora** y rechaza pedidos de otros sitios. Sin eso, cualquier web abierta en el navegador podría gastar el uso de Claude.
- **Las cuentas las hace el código.** La tabla de posiciones se calcula y se le pasa hecha al modelo.
- **Preguntas de ajuste y de medición separadas.** Con 20 elegí las instrucciones y el umbral de la búsqueda, en dos corridas que también están guardadas (`ajuste-1` es la primera). Las otras 40 quedaron en un commit antes de la primera corrida de medición.
- **Corrector sin IA.** Cada pregunta tiene los datos que la respuesta debe incluir. Es más rígido que usar otro modelo como juez, pero da siempre lo mismo, no cuesta y se puede leer.
- **Sin dependencias.** El servidor, la búsqueda y la llamada usan la biblioteca estándar de Python. Solo los tests necesitan pytest.

## Datos

- **Reglamento:** es el texto público de la Liga de Verano 26/27 de Parque Tenis Club. Está copiado tal cual, salvo que se quitaron la portada, el índice, los títulos de capítulo y los nombres de los organizadores, y la tabla de puntos pasó a texto.
- **Fixture:** ficticio. Los equipos, los partidos y los resultados son inventados, sin nombres de jugadores.

El asistente es una demostración y no una fuente oficial: ante una duda, vale el reglamento publicado y lo que diga la organización.

## Qué aprendí

- **No todo necesita RAG.** Con un texto corto, buscar fragmentos agrega complejidad y pierde información. Conviene medir antes de sumarlo.
- **Evaluar es la mitad del trabajo.** Hay que armar preguntas con trampa, separar las de ajuste de las de medición y revisar también al corrector, que se equivoca.
- **Una cita real no garantiza una respuesta correcta.** El código puede comprobar que la frase existe, pero no que respalde lo que se afirma. Si se cita «se exige que los capitanes ordenen la lista» y se omite el «No» del principio, la frase está en el texto y dice lo contrario.
- **La IA encontró un hueco en nuestro reglamento.** Marcó que el desempate por «partidos» no aclara si se cuentan los dobles o las series. Como organizador, lo daba por sabido.

## Cómo se hizo

Lo desarrolla Nicolas Delorte, estudiante de Ingeniería en Sistemas (UTN FRBA), con asistencia de IA (Claude Code).

## Licencia

El código, bajo [MIT](LICENSE). El texto del reglamento pertenece a Parque Tenis Club y se incluye solo como dato de ejemplo.
