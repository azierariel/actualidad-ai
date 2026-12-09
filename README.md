# Actualidad AI

Convierte un video de YouTube o X en un corto vertical de más de 60 segundos y hasta 90. Basta con pasar el enlace.

## Inicio rápido (Linux)

```bash
sudo apt-get install ffmpeg fonts-dejavu-core
python -m venv .venv
source .venv/bin/activate
pip install -e '.[clip]'
actualidad 'URL_DEL_VIDEO'
```

El MP4 se guarda en `work/corto-<id>.mp4`, con zócalo y subtítulos integrados. Por defecto Whisper transcribe localmente el video antes de cortar. El programa busca señales de un gancho en las palabras de los primeros tres segundos de cada apertura candidata y prioriza terminar en una frase relevante de consecuencia o resultado. Une tres tramos separados cuando encuentra una combinación que cabe entre más de 60 y hasta 90 segundos, y ajusta los subtítulos a cada corte. Si no encuentra una combinación, toma un tramo corrido: cerca del momento más repetido si YouTube lo indica, o desde el principio. Si el tramo disponible dura 60 segundos o menos, el comando lo rechaza.

`--start` fuerza un recorte corrido. También puedes ajustar `--duration`, `--title` y `--out`. Se conserva el encuadre del original dentro de un MP4 vertical de 1080×1920. Usa videos propios o con permiso de reutilización.

La instalación local usa FFmpeg con `libass`, fuentes DejaVu y, para YouTube, [Deno 2.3+ o Node.js 22+](https://github.com/yt-dlp/yt-dlp/wiki/EJS) en el `PATH`. La primera transcripción descarga el modelo `small` de Whisper; no se necesita una clave de API.

## Transformaciones satisfactorias: @trafalgar_troglodyte

Este canal busca en YouTube por palabras clave de limpieza, organización y restauración en vez de usar RSS o tendencias de X. Requiere `YOUTUBE_API_KEY`, la instalación `.[clip]` y [OpenCode V2](https://opencode.ai/docs/) con un proveedor conectado y `TRANSFORMATIONS_EDITOR_MODEL` configurado (`proveedor/modelo` con visión). No usa transcripción ni voz sintética.

```bash
# Genera hasta completar el cupo de hoy, sin contactar a Buffer.
actualidad transformations generate --dry-run
```

Consulta hasta 10 resultados por palabra clave, de los últimos 30 días. Descarta directos y fuentes de menos de 61 segundos o más de 10 minutos. Ordena los candidatos por vistas por hora, tasa de me gusta y comentarios, vistas relativas al tamaño del canal y antigüedad. Aplica pesos de 45%, 20%, 20% y 15% respectivamente, con escala logarítmica para las primeras tres métricas y lineal para la antigüedad; si el recuento de suscriptores está oculto, omite ese aporte. El ranking queda en `candidates/AAAA-MM-DD.json`. En ese orden, el editor y el revisor visual comprueban que se vea el mismo objeto o superficie antes, durante y después.

Cada borrador queda en `work/satisfying-transformations/drafts/ID_DE_YOUTUBE/` con `video.mp4`, `caption.txt` y `review.json`. El MP4 es 1080×1920, de 61–90 segundos, con un gancho visual y una frase breve en los primeros dos segundos. El resultado completo se muestra al final. Las descripciones y los 3–5 hashtags se generan en inglés.

| Variable | Efecto |
|---|---|
| `TRANSFORMATIONS_KEYWORDS` | Búsquedas separadas por coma. Los valores iniciales están en `.env.example`. |
| `TRANSFORMATIONS_LANGUAGE` | Código de idioma para priorizar resultados y redactar el gancho, `en` por defecto. La descripción de TikTok sigue en inglés. |
| `TRANSFORMATIONS_MAX_SECONDS` | Duración máxima del corte, de 61 a 90 segundos; por defecto, 90. |
| `TRANSFORMATIONS_PER_DAY` | Cantidad de borradores por día UTC; por defecto, 2. Reintentar el mismo día solo completa el cupo pendiente. |
| `TRANSFORMATIONS_STORAGE_DIR` | Carpeta persistente para ranking, borradores e historial; por defecto, `work/satisfying-transformations`. |
| `TRANSFORMATIONS_AUDIO` | `muted` por defecto. Usa `original` solo si el audio de las fuentes se puede reutilizar. |
| `BUFFER_TRANSFORMATIONS_TIKTOK_CHANNEL_ID` | ID de [la conexión de Buffer para este canal](https://publish.buffer.com/channels/6b1960ac5ead0a865d6dc38e/schedule): `6b1960ac5ead0a865d6dc38e`. |

La búsqueda y los metadatos de cada candidato deben marcarlo como Creative Commons. Esa marca no verifica los derechos sobre material de terceros: antes de aprobar, comprueba los permisos, la atribución que exija la licencia, la originalidad y, si se usó, el audio. Descarta el borrador si no puedes cumplir las condiciones de reutilización. La descripción no añade líneas automáticas de crédito.

### Aprobación y frecuencia de publicación

```bash
actualidad transformations approve ID_DE_YOUTUBE --confirm-review
actualidad transformations publish ID_DE_YOUTUBE --confirm-publish
```

Primero mira el MP4 y lee su descripción. `approve` registra tu revisión humana y comprueba que sea el MP4 validado. Si el material contiene imagen, audio o escenas realistas generados o modificados sustancialmente con IA, añade `--ai-generated` al aprobar para informar a TikTok. La selección de cortes y el rótulo por sí solos no activan la etiqueta. Este canal usa la decisión de su revisión y no el interruptor de IA del canal de noticias.

Solo `publish` usa `BUFFER_API_KEY` y el ID del canal de transformaciones. Tras la confirmación, Buffer lo programa en la siguiente franja disponible. Configura la frecuencia de publicación en el [horario de Buffer](https://publish.buffer.com/channels/6b1960ac5ead0a865d6dc38e/schedule), por ejemplo con dos franjas al día. El cupo de generación es independiente de esas franjas. Conserva los borradores y `publishing-history/` de ese mismo almacenamiento: se descartan IDs y archivos idénticos ya procesados y cada envío a la cola queda registrado en un comprobante. La deduplicación por archivo no identifica reediciones de un mismo video. Si un comprobante queda en `submitting`, consulta Buffer antes de reintentar.

`generate` también funciona sin `--dry-run` y siempre se limita a borradores. Para preparar dos al día, invoca ese comando a diario desde el planificador de tu equipo, con la misma carpeta persistente; no hay una tarea de generación o publicación activada en el repositorio. Pruebas: `pip install -e '.[test]'` y `pytest -q`.

## Montaje editorial con OpenCode

Con [OpenCode V2](https://opencode.ai/docs/) instalado, un proveedor conectado y un modelo que acepte imágenes:

```bash
actualidad clip 'URL_DEL_VIDEO' --editor-model 'PROVEEDOR/MODELO' --out work/editorial.mp4
actualidad buscar-corto 'tema' --channel 'ID_DEL_CANAL_AUTORIZADO' --editor-model 'PROVEEDOR/MODELO'
```

Whisper transcribe la voz y FFmpeg arma hojas de fotogramas de las tomas originales. OpenCode propone cortes de audio e imagen por separado y el encuadre de cada toma. El render valida los tiempos, deja alrededor de medio segundo entre bloques de voz cuando no hay ya una pausa suficiente, y sincroniza los subtítulos con la voz.

Una segunda sesión de OpenCode, con el mismo modelo, revisa fotogramas del **MP4 renderizado** junto con sus subtítulos y la línea de tiempo. Comprueba que el gancho diga en los primeros tres segundos qué va a descubrir el espectador y que la respuesta se complete en el último segundo. También revisa correspondencia entre imágenes y relato, encuadre, publicidad y legibilidad. Si lo rechaza, el editor recibe las observaciones y puede corregirlo una vez. El MP4 y `*.montaje.json` solo se guardan tras la aprobación explícita del render correspondiente; si la revisión falla o el segundo corte tampoco pasa, el comando informa el motivo. El manifiesto registra la aprobación del modelo.

Si otro servicio realizó la descarga, `clip --source-dir CARPETA` lee el original sin volver a descargarlo. `CARPETA/metadata.json` debe incluir `url` (la misma que se pasa a `clip`), `filepath` (nombre del archivo en la carpeta) y `title`. Para limitar la búsqueda a fuentes con licencia Creative Commons indicada por YouTube, usa `buscar-corto --creative-commons-only`.

Para ejecutarlo en Docker, construye la imagen con `docker build --target editorial -t actualidad-ai:editorial .`. Pasa al contenedor la credencial del proveedor como variable de entorno y monta `work/` para recuperar el MP4 y su plan. En un Docker Schedule usa ese mismo comando dentro del sandbox y exporta ambos archivos a un destino persistente antes de que termine el job.

## Tendencias en X

Puedes consultar tendencias manualmente en [Explorar](https://x.com/explore) y pegar una URL en `actualidad clip`. Para consultar tendencias por CLI, configura `X_BEARER_TOKEN` en `.env` con el token de una app de [X Developer](https://console.x.com/). La API [cobra por consulta](https://docs.x.com/x-api/getting-started/pricing).

```bash
actualidad trends --woeid 1 --limit 10 --out work/trends.json
```

`1` consulta tendencias mundiales; para otra región usa su [WOEID](https://docs.x.com/x-api/trends/trend-locations/introduction). El JSON guarda la ubicación, las tendencias en el orden de X, el volumen cuando está disponible y un enlace para buscar cada tema entre publicaciones con video. Abre el resultado de interés y pasa la URL de la publicación a `actualidad clip`.

## Ejecución diaria

Para el flujo editorial, configura `OPENAI_API_KEY` y, opcionalmente, `YOUTUBE_API_KEY` en `.env`. La demo editorial (`actualidad render examples/demo.json --offline --small --out work/demo`) usa eSpeak y referencias ficticias.

```bash
actualidad daily --feeds examples/feeds.json --out "work/$(date +%F)"
```

El comando recolecta RSS recientes, pide al LLM que encuentre un tema compartido por distintos medios, crea un guion, busca videos de YouTube si hay clave y genera video, subtítulos visuales y metadatos. Los candidatos y fuentes se guardan en JSON. Los RSS son configurables y pueden cambiar o fallar. No descarga YouTube ni incluye automáticamente material de terceros. Los extractos RSS pueden ser insuficientes para un reportaje: agregar notas verificadas al archivo de fuentes antes de generar la versión final. Revisar independencia real de fuentes, ya que el código solo comprueba URLs y/o nombres de proveedor distintos.

## Control editorial y clips

```bash
actualidad discover --feeds examples/feeds.json --out work/candidates.json
actualidad youtube 'tema de interés' --out work/youtube.json
actualidad transcribe media/interview.mp4 --out work/transcript.json
# Seleccionar y enriquecer al menos dos fuentes pertinentes, guardar en work/sources.json.
# Copiar examples/clips.example.json a work/clips.json, completar los datos reales
# e insertar la transcripción revisada en la propiedad transcript.
actualidad plan --topic 'tema de interés' --sources work/sources.json --clips work/clips.json --out work/draft.json
actualidad render work/draft.json --out work/video
```

Sin clips, omitir `--clips`. Las fuentes son una lista de objetos con `id`, `title`, `url`, `publisher`, `published` y `excerpt` (se pueden añadir notas propias verificadas). El manifiesto de clips tiene archivo local, URL original, crédito, categoría de derechos, evidencia y transcripción con timestamps. Los archivos deben obtenerse por un medio permitido. La aplicación comprueba la presencia de evidencia declarada, no autentica licencias. La IA elige intervalos y puede usar el audio original (`quote`) o material visual con narración propia (`narration`). Una cita debe coincidir con un segmento de la transcripción revisada. El máximo de 12 segundos por clip y 20 segundos de citas es una decisión editorial, no una excepción legal. No clonar voces de terceros.

Cada salida contiene:
- `video.mp4`: render final con subtítulos integrados.
- `caption.txt`: descripción, aviso de IA y enlaces a fuentes.
- `review.json`: duración real, hash del video, citas, fuentes y checklist.
- `assets/`: archivos intermedios de audio, tarjetas y segmentos.

Si la narración queda fuera de 65–90 segundos, ajustar el guion y volver a renderizar; no se rellena artificialmente. Para noticias sensibles, comprobar fechas, atribuciones, cifras, contexto y que las imágenes correspondan al evento. Escuchar el audio original y contrastarlo con la transcripción. El sistema no verifica los hechos automáticamente. Una persona debe comprobar también los derechos, originalidad, etiquetas IA y calidad visual.

```bash
actualidad approve work/video --confirm-facts-rights-originality-label-quality
```

Solo usar el comando anterior después de la revisión. Puedes subir manualmente desde [TikTok Studio](https://www.tiktok.com/tiktokstudio) o usar la integración con Buffer.

## Publicación automática en TikTok

Conecta tu cuenta de TikTok a Buffer y configura al menos un horario de publicación. En `.env`, agrega una [clave de Buffer](https://publish.buffer.com/settings/api) con permisos `account:read`, `assets:write` y `posts:write` en `BUFFER_API_KEY`. Guarda el ID del canal TikTok en `BUFFER_TIKTOK_CHANNEL_ID` (puedes consultarlo con [Get Organizations](https://developers.buffer.com/examples/get-organizations.html) y [Get Channels](https://developers.buffer.com/examples/get-channels.html)).

```bash
actualidad publish-tiktok work/clip.mp4 --caption 'Texto de la publicación' --confirm-publish
```

El comando sube el MP4 (más de 60 segundos y hasta 100 MiB) y lo coloca en la siguiente franja de la cola de Buffer, que lo publica automáticamente en TikTok. Usa `--confirm-publish` solo con videos revisados y con derechos de publicación. Los renders del flujo editorial requieren `approve`.

Para un montaje de OpenCode, `publish-tiktok --editorial-caption` usa la descripción en inglés y los hashtags del manifiesto. El comando requiere la aprobación explícita y comprueba que el MP4 coincida con el que aprobó el revisor.

En el flujo de noticias, `BUFFER_TIKTOK_AI_LABEL=false` en `.env` desactiva la etiqueta de contenido generado con IA, incluso si se usa `--ai-generated` o si `review.json` marca el video como generado con IA. Con el ajuste en `true` o sin definir, se conserva el comportamiento de `--ai-generated` y `review.json`.

Para recortar y encolar en una sola ejecución, autoriza la publicación del corto generado a partir de un video propio o autorizado:

```bash
actualidad clip 'URL_DEL_VIDEO' --out work/clip-nuevo.mp4 --confirm-publish
```

En ese modo la ruta de salida debe ser nueva. Si ya revisaste un MP4 existente o solo falló la subida, envíalo con `publish-tiktok`. El texto de la publicación usa el título y los hashtags del canal salvo que indiques `--caption`.

El comprobante local `*.tiktok.json` registra el ID y el estado devuelto por Buffer. Si la programación queda sin confirmar, revisa la cola de Buffer antes de volver a enviarlo. Que un video entre en la cola no significa que ya esté publicado.

## Docker

```bash
docker build -t actualidad-ai .
mkdir -p work
docker run --rm -v "$PWD/work:/app/work" actualidad-ai render examples/demo.json --offline --small --out work/demo
docker run --rm -v "$PWD/work:/app/work" -v actualidad-modelos:/root/.cache/huggingface \
  actualidad-ai 'URL_DEL_VIDEO'
# Con claves: docker run --rm --env-file .env -v "$PWD/work:/app/work" actualidad-ai daily --feeds examples/feeds.json --out work/today
```

La imagen incluye Deno y Whisper. Para fuentes o clips propios del flujo editorial, montar los directorios correspondientes. Para automatizar, ejecutar `daily` mediante cron o un job de Cloud Run con credenciales en Secret Manager y un volumen o exportación persistente; no se incluye infraestructura desplegada ni programación activa.

### Docker Cloud Sandboxes

Con [acceso cloud activo](https://docs.docker.com/ai/sandboxes/cloud/#prerequisites), `sbx` 0.45+ y `YOUTUBE_API_KEY` en `.env` o en el entorno:

```bash
sbx login
sbx --cloud diagnose
bash scripts/cloud-corto.sh 'ukraine war'                         # solo búsqueda
bash scripts/cloud-corto.sh 'ukraine war' 'ID_DEL_CANAL_AUTORIZADO' # búsqueda y borrador MP4
```

Con un canal, el script usa `buscar-corto`: toma el resultado más relevante de las últimas 72 horas en ese canal que dure más de 60 segundos y no esté en directo. El ID del canal empieza con `UC`. El MP4 es un borrador hecho con el recortador actual; hay que revisar el montaje de imagen y audio antes de publicarlo. Para publicar un MP4 revisado se puede usar `publish-tiktok`.

El script crea un sandbox nuevo por ejecución (cómputo facturado por Docker): 2 vCPU y 4 GiB para búsqueda, o 4 vCPU y 8 GiB para transcripción y render. Sube solo los archivos de la aplicación y pasa la clave de YouTube al ejecutar el contenedor. Copia los resultados a `work/actualidad-…/` y elimina el sandbox. Si la transferencia falla, se puede recuperar la carpeta `output` antes de que expire a las dos horas. El script se puede invocar desde un planificador externo; cada sandbox arranca sin historial de ejecuciones anteriores.

## Reglas y límites

- TikTok Creator Rewards: contenido original de más de un minuto, 10.000 seguidores, 100.000 vistas en 30 días y país elegible. No garantiza aceptación de contenido generado con IA, gráficos estáticos o clips licenciados. Los recortes y modificaciones menores de contenido ajeno pueden ser rechazados.
- La API de YouTube se utiliza únicamente para descubrir metadatos y enlaces; no descarga contenido audiovisual. Ver términos y permisos del titular.
- La voz sintética debe identificarse; nunca simular declaraciones de personas reales.
- El render de noticias usa tarjetas gráficas simples y clips opcionales; aún no incluye seguimiento automático de caras, B-roll generado, ranking de tendencias por volumen, recuperación de artículos completos, deduplicación entre días, almacenamiento cloud ni interfaz web.
- No se probaron APIs reales, RSS externos, Whisper o Docker en esta entrega; las pruebas locales cubren validación y render de demo. Revisar versiones/modelos y disponibilidad de feeds antes de producción.

Referencias oficiales:
- https://support.tiktok.com/en/business-and-creator/creator-rewards-program/how-is-the-creator-rewards-program-different-from-the-tiktok-creator-fund
- https://support.tiktok.com/en/using-tiktok/creating-videos/ai-generated-content
- https://developers.tiktok.com/docs/en/content-sharing-guidelines
- https://developers.google.com/youtube/terms/developer-policies/
