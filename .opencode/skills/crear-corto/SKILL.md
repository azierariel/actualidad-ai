---
name: Crear un corto
description: Ejecuta el pipeline editorial de Actualidad AI cuando el usuario pide un corto, short o borrador para TikTok. Cruza noticias recientes y tendencias públicas, encuentra el video base y entrega el MP4 revisado.
---

# Crear un corto de actualidad

Ejecuta el flujo y entrega el corto cuando el usuario lo pida, aunque no indique un tema. Trabaja desde la raíz de Actualidad AI y sigue `AGENTS.md`. Usa una carpeta nueva dentro de `work/` para los resultados.

## 1. Detectar la noticia

- Si el usuario da un enlace de YouTube o X como video base, úsalo directamente con `actualidad clip URL --editor-model MODELO --out SALIDA/corto.mp4`.
- Si no da video base, corre `actualidad discover --feeds ARCHIVO --hours 24 --out SALIDA/noticias.json`. Usa los RSS que indique el usuario o `examples/feeds-ucrania.json` para la cobertura habitual de Ucrania. Para otros temas, usa `examples/feeds.json` o medios con RSS públicos pertinentes al ámbito pedido.
- Consulta en paralelo el [RSS público de Google Trends](https://trends.google.com/trending/rss?geo=US). Usa el país de la audiencia si el usuario lo especifica; si no, usa `US`. Cruza los títulos y temas relacionados con los RSS. Prioriza coincidencias del mismo hecho, no solo de un país o una palabra. Usa el interés de búsqueda como señal para ordenar los temas. No añadas un proveedor ni uses la API paga de X para este paso.
- Elige un hecho reciente respaldado por dos medios independientes. Dos republicaciones del mismo despacho no cuentan. Si ninguna tendencia coincide o el feed de tendencias falla, elige la noticia reciente mejor respaldada dentro del tema pedido. Para actualidad bélica, céntrate en hechos de interés público ya reportados, como consecuencias, decisiones o declaraciones.

## 2. Buscar el original y montar

Usa el modelo con visión que indique el usuario o el que ya emplea `scripts/home-corto.sh`. Con la noticia concreta, ejecuta:

```bash
actualidad buscar-corto 'HECHO_CONCRETO' --feeds ARCHIVO \
  --editor-model MODELO --out SALIDA
```

`buscar-corto` vuelve a contrastar el hecho con los RSS y busca el original en YouTube sin filtrar por canal ni licencia. Para el gancho, usa el contexto de la noticia y lo que el video original permita mostrar y contar.

Usa la instalación local si está lista. Si faltan las herramientas de render y Docker está disponible, construye el target `editorial` del `Dockerfile` y ejecuta los mismos subcomandos en el contenedor. Pasa las credenciales existentes mediante `.env` o el entorno, monta la carpeta de salida y cualquier archivo RSS personalizado, y reutiliza el volumen de Whisper descrito en `README.md`. No imprimas claves. Si ningún candidato permite un montaje aprobado, prueba otro hecho corroborado cuando el alcance del pedido lo permita; si no, comunica el bloqueo concreto.

## 3. Entregar el corto

- Conserva el montaje y la revisión editorial del pipeline: vertical de unos 30 segundos, audio e imagen montados por separado y tomas solo del original. Usa entrevistas como voz en off salvo cuando la intervención sea la noticia. El gancho factual promete qué se entenderá en los primeros tres segundos y la respuesta se completa en el último segundo, sin relleno.
- Comprueba que existen el MP4 y su `*.montaje.json`, con `editorial_review.approved: true`. Entrega el archivo, la duración y la descripción en inglés del manifiesto con sus 3–5 hashtags, sin líneas de crédito ni frases sobre permisos. Para el flujo de noticias, señala el hecho elegido y enlaza `investigacion.json`.
- Una petición de crear el corto produce un borrador local: no pases `--confirm-publish`. Si se pide publicar, usa el flujo de publicación del proyecto con la aprobación y la etiqueta de IA que correspondan.
