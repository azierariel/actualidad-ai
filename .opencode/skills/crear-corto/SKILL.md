---
name: Crear un corto
description: Ejecuta el pipeline editorial de Actualidad AI cuando el usuario pide un corto, short o borrador para TikTok. Cruza noticias recientes y tendencias públicas, encuentra el video base y entrega el MP4 revisado.
---

# Crear un corto de actualidad

Ejecuta el flujo y entrega el corto cuando el usuario lo pida, aunque no indique un tema. Trabaja desde la raíz de Actualidad AI y sigue `AGENTS.md`. Usa una carpeta nueva dentro de `work/` para los resultados.

## 1. Detectar la noticia

- Si el usuario da un enlace de YouTube o X como video base, úsalo directamente con `actualidad clip URL --editor-model MODELO --out SALIDA/corto.mp4`.
- Si no da video base, corre `actualidad discover --feeds ARCHIVO --hours 24 --out SALIDA/noticias.json`. Usa los RSS que indique el usuario. Sin tema explícito, usa `examples/feeds-conflictos.json` para comparar Ucrania con conflictos armados relacionados con Irán. Si pide solo Ucrania, usa `examples/feeds-ucrania.json`; para otros temas, usa `examples/feeds.json` o medios con RSS públicos del ámbito pertinente.
- Consulta en paralelo el [RSS público de Google Trends](https://trends.google.com/trending/rss?geo=US). Usa el país de la audiencia si el usuario lo especifica; si no, usa `US`. Cruza los títulos y temas relacionados con los RSS. Prioriza coincidencias del mismo hecho, no solo de un país o una palabra. Usa el interés de búsqueda como señal para ordenar los temas. No añadas un proveedor ni uses la API paga de X para este paso.
- Exige dos coberturas independientes del mismo hecho; dos republicaciones de un despacho no cuentan. En actualidad bélica, ordena los hechos corroborados por su impacto y por la disponibilidad de video pertinente: prioriza ataques con daños visibles, consecuencias directas y cambios del frente ya confirmados. Entre hechos de impacto y material comparables, favorece el que coincida con una tendencia. Deja atrás los inconvenientes cotidianos, declaraciones de rutina y videos genéricos. Para el frente, usa hechos ya reportados y evita el seguimiento táctico en tiempo real.

## 2. Buscar el original y montar

Usa el modelo con visión que indique el usuario o el que ya emplea `scripts/home-corto.sh`. Con la noticia concreta, ejecuta:

```bash
actualidad buscar-corto 'HECHO_CONCRETO' --feeds ARCHIVO \
  --editor-model MODELO --out SALIDA
```

`buscar-corto` vuelve a contrastar el hecho con los RSS y busca el original en YouTube sin filtrar por canal ni licencia. Si la consulta devuelve poco, prueba con el lugar y el hecho en pocas palabras, usando el nombre local cuando convenga. Comprueba el lugar y la fecha de las tomas que presentes como registro del hecho. Para un ataque o un cambio en el frente, abre con la toma más clara del hecho o de sus consecuencias y un gancho que diga qué se va a entender. Si para ese hecho solo encuentras declaraciones o imágenes de contexto, prueba otro hecho corroborado.

El corto completo debe estar en inglés: voz principal (incluido el gancho), subtítulos, título, rótulos, descripción y hashtags. Si el original no tiene voz aprovechable en inglés, usa sus tomas con narración editorial en inglés, sin imitar ni atribuir esa voz a quien aparece en el original. Si usas voz sintética realista, indica que corresponde la etiqueta de IA en TikTok.

Usa la instalación local si está lista. Si faltan las herramientas de render y Docker está disponible, construye el target `editorial` del `Dockerfile` y ejecuta los mismos subcomandos en el contenedor. Pasa las credenciales existentes mediante `.env` o el entorno, monta la carpeta de salida y cualquier archivo RSS personalizado, y reutiliza el volumen de Whisper descrito en `README.md`. No imprimas claves. Si ningún candidato permite un montaje aprobado, prueba otro hecho corroborado cuando el alcance del pedido lo permita; si no, comunica el bloqueo concreto.

## 3. Entregar el corto

- Conserva el montaje y la revisión editorial del pipeline: vertical de unos 30 segundos, audio e imagen montados por separado y tomas solo del original. Usa entrevistas como voz en off salvo cuando la intervención sea la noticia. El gancho factual promete qué se entenderá en los primeros tres segundos y la respuesta se completa en el último segundo, sin relleno.
- Comprueba en el MP4 final que la voz principal, los subtítulos y los rótulos estén en inglés, y que su `*.montaje.json` tenga `editorial_review.approved: true`. Entrega el archivo, la duración y la descripción en inglés del manifiesto con sus 3–5 hashtags, sin líneas de crédito ni frases sobre permisos. Para el flujo de noticias, señala el hecho elegido y enlaza `investigacion.json`.
- Una petición de crear el corto produce un borrador local: no pases `--confirm-publish`. Si se pide publicar, usa el flujo de publicación del proyecto con la aprobación y la etiqueta de IA que correspondan.
