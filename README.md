# Actualidad AI

## Canal deportivo · Premier League

Genera una previa vertical de unos 30 segundos: narración en español, gráficos propios, resultados recientes y probabilidades de victoria local, empate y victoria visitante. La descripción y los cuatro hashtags están en inglés.

```bash
sudo apt-get install ffmpeg fonts-dejavu-core espeak
pip install -e .
actualidad sports --demo
```

La demo descarga de [OpenFootball](https://github.com/openfootball/football.json) los resultados anteriores al Arsenal–Tottenham del 23/11/2025 y usa eSpeak. El archivo `work/sports/demo/video.mp4` es una reconstrucción histórica, bloqueada para publicación.

Para una previa actual, configura `FOOTBALL_DATA_TOKEN` ([registro gratuito](https://www.football-data.org/client/register)) y `OPENAI_API_KEY` para la voz sintética. Ejecuta `actualidad sports`. Una consulta a [football-data.org](https://www.football-data.org/pricing) trae la temporada. El comando elige el próximo partido con hora confirmada de hoy o mañana en Londres. El plan gratuito tiene demoras: verifica fecha y horario antes de publicar.

El modelo usa solo partidos terminados y exige cinco en casa del local y cinco salidas del visitante. Ajusta cada promedio con el equivalente a cinco partidos al promedio de liga en esa condición y combina ataque y defensa mediante dos distribuciones de Poisson independientes. La racha de cinco se muestra como contexto, sin darle peso adicional. Los goles estimados provienen de marcadores, no de datos de tiros (xG).

En 835 partidos de Premier League de 2023/24 a 2025/26 con muestra suficiente, usando solo fechas anteriores de cada temporada, el error de Brier multiclase (suma sobre los tres resultados, menor es mejor) fue 0,612 con ajuste, 0,626 sin ajuste y 0,655 usando las frecuencias de la liga. Es una comparación histórica, no una garantía de acierto.

### Publicación del canal deportivo

En `work/sports/<id>/` quedan `video.mp4`, `caption.txt` y `review.json` con los datos del cálculo. Para encolar una previa revisada, conecta el nuevo TikTok a Buffer y configura `BUFFER_API_KEY` y `BUFFER_SPORTS_TIKTOK_CHANNEL_ID` en `.env`. El ID debe ser distinto al de noticias. Comprueba que la próxima franja libre sea anterior al partido: Buffer usa la cola automática.

```bash
dir=work/sports/ID_DEL_PARTIDO
actualidad approve "$dir" --confirm-facts-rights-originality-label-quality
actualidad publish-tiktok "$dir/video.mp4" --caption "$(cat "$dir/caption.txt")" --confirm-publish
```

Mantén el MP4 junto a su `review.json`: identifica el canal, la hora de inicio y la etiqueta de IA por la narración sintética. `sports` solo genera borradores.

## Canal de noticias

Convierte un video de YouTube o X en un corto vertical de hasta 30 segundos por defecto. Basta con pasar el enlace.

## Inicio rápido (Linux)

```bash
sudo apt-get install ffmpeg fonts-dejavu-core
python -m venv .venv
source .venv/bin/activate
pip install -e '.[clip]'
actualidad 'URL_DEL_VIDEO'
```

El MP4 se guarda en `work/corto-<id>.mp4`, con zócalo y subtítulos integrados. Por defecto Whisper transcribe localmente el video antes de cortar. El programa busca señales de un gancho en las palabras de los primeros tres segundos de cada apertura candidata y prioriza terminar en una frase relevante de consecuencia o resultado. Une tres tramos separados cuando encuentra una combinación que cabe en la duración elegida, y ajusta los subtítulos a cada corte. Si no encuentra una combinación, toma un tramo corrido: cerca del momento más repetido si YouTube lo indica, o desde el principio.

`--start` fuerza un recorte corrido. `--duration` permite fijar un máximo de hasta 90 segundos; si queda menos material, el recorte puede ser más breve. También puedes ajustar `--title` y `--out`. Se conserva el encuadre del original dentro de un MP4 vertical de 1080×1920. Usa videos propios o con permiso de reutilización.

La instalación local usa FFmpeg con `libass`, fuentes DejaVu y, para YouTube, [Deno 2.3+ o Node.js 22+](https://github.com/yt-dlp/yt-dlp/wiki/EJS) en el `PATH`. La primera transcripción descarga el modelo `small` de Whisper; no se necesita una clave de API.

### Montaje editorial con OpenCode

Con [OpenCode V2](https://opencode.ai/docs/) instalado, un proveedor conectado y un modelo que acepte imágenes:

```bash
actualidad clip 'URL_DEL_VIDEO' --editor-model 'PROVEEDOR/MODELO' --out work/editorial.mp4
actualidad buscar-corto 'tema' --editor-model 'PROVEEDOR/MODELO'
```

Whisper transcribe la voz y FFmpeg arma hojas de fotogramas de las tomas originales. OpenCode propone cortes de audio e imagen por separado y el encuadre de cada toma. El render valida los tiempos, deja alrededor de medio segundo entre bloques de voz cuando no hay ya una pausa suficiente, y sincroniza los subtítulos con la voz.

Una segunda sesión de OpenCode, con el mismo modelo, revisa fotogramas del **MP4 renderizado** junto con sus subtítulos y la línea de tiempo. Comprueba que el gancho diga en los primeros tres segundos qué va a descubrir el espectador y que la respuesta se complete en el último segundo. También revisa correspondencia entre imágenes y relato, encuadre, publicidad y legibilidad. Si lo rechaza, el editor recibe las observaciones y puede corregirlo una vez. El MP4 y `*.montaje.json` solo se guardan tras la aprobación explícita del render correspondiente; si la revisión falla o el segundo corte tampoco pasa, el comando informa el motivo. El manifiesto registra la aprobación del modelo.

Si otro servicio realizó la descarga, `clip --source-dir CARPETA` lee el original sin volver a descargarlo. `CARPETA/metadata.json` debe incluir `url` (la misma que se pasa a `clip`), `filepath` (nombre del archivo en la carpeta) y `title`.

Para ejecutarlo en Docker, construye la imagen con `docker build --target editorial -t actualidad-ai:editorial .`. Pasa al contenedor la credencial del proveedor como variable de entorno y monta `work/` para recuperar el MP4 y su plan. En un Docker Schedule usa ese mismo comando dentro del sandbox y exporta ambos archivos a un destino persistente antes de que termine el job.

### Detectar noticias con RSS

Usa `--feeds` con una lista JSON de URLs RSS o Atom públicas:

```bash
actualidad buscar-corto 'Guerra de Ucrania o conflictos armados relacionados con Irán' \
  --feeds examples/feeds-conflictos.json \
  --editor-model 'PROVEEDOR/MODELO'
```

En cada ejecución, el editor busca un hecho concreto de las últimas 24 horas cubierto por dos medios RSS. Guarda el hecho, las fuentes y las consultas en `investigacion.json` y busca el video base en YouTube sin filtrar por canal ni licencia. Si la primera consulta no devuelve candidatos, prueba la alternativa cuando está disponible. Si no hay suficiente cobertura RSS, la ejecución termina sin elegir un tema.

Para actualidad bélica, prioriza ataques con daños visibles y cambios confirmados en el frente que tengan imágenes del hecho o de sus consecuencias. Para cubrir solo Ucrania, usa `examples/feeds-ucrania.json` y limita el tema a Ucrania.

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

El comando sube el MP4 (hasta 100 MiB, incluidos videos de menos de un minuto) y lo coloca en la siguiente franja de la cola de Buffer, que lo publica automáticamente en TikTok. Usa `--confirm-publish` solo con videos revisados y con derechos de publicación. Los renders del flujo editorial requieren `approve`.

Para un montaje de OpenCode, `publish-tiktok --editorial-caption` usa la descripción en inglés y los hashtags del manifiesto. El comando requiere la aprobación explícita y comprueba que el MP4 coincida con el que aprobó el revisor.

La etiqueta de IA se decide por video según las [reglas de TikTok](https://support.tiktok.com/en/using-tiktok/creating-videos/ai-generated-content). Usa `publish-tiktok --ai-generated` si el video contiene imagen, audio o escenas realistas generados o modificados sustancialmente con IA. Para `video.mp4` con una revisión aprobada, Buffer también recibe la etiqueta si `review.json` indica `ai_generated: true`. Recortar o subtitular material original con ayuda de IA no exige la etiqueta.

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
bash scripts/cloud-corto.sh 'ukraine war'           # solo búsqueda
bash scripts/cloud-corto.sh 'ukraine war' --preview # búsqueda y borrador MP4
```

Con `--preview`, el script usa `buscar-corto`: considera videos relevantes de las últimas 72 horas que no estén en directo, sin filtrar por canal ni licencia. OpenCode monta un corto de hasta 30 segundos y revisa el resultado con DeepSeek V4P1 Flash en Fireworks. Para este modo, configura un secreto de Docker Cloud que exponga `FIREWORKS_API_KEY` al sandbox. El MP4 solo se exporta si Fireworks lo aprueba. Para publicar un MP4 revisado se puede usar `publish-tiktok`.

El script crea un sandbox nuevo por ejecución (cómputo facturado por Docker): 2 vCPU y 4 GiB para búsqueda, o 4 vCPU y 8 GiB para transcripción y render. Sube solo los archivos de la aplicación y pasa la clave de YouTube al ejecutar el contenedor. Copia los resultados a `work/actualidad-…/` y elimina el sandbox. Si la transferencia falla, se puede recuperar la carpeta `output` antes de que expire a las dos horas. El script se puede invocar desde un planificador externo; cada sandbox arranca sin historial de ejecuciones anteriores.

## Reglas y límites

- TikTok Creator Rewards: contenido original de más de un minuto, 10.000 seguidores, 100.000 vistas en 30 días y país elegible. No garantiza aceptación de contenido generado con IA, gráficos estáticos o clips licenciados. Los recortes y modificaciones menores de contenido ajeno pueden ser rechazados.
- La API de YouTube se utiliza únicamente para descubrir metadatos y enlaces; no descarga contenido audiovisual. Ver términos y permisos del titular.
- La voz sintética debe identificarse; nunca simular declaraciones de personas reales.
- El render actual usa tarjetas gráficas simples y clips opcionales; aún no incluye seguimiento automático de caras, B-roll generado, ranking de tendencias por volumen, recuperación de artículos completos, deduplicación entre días, almacenamiento cloud ni interfaz web.
- No se probaron APIs reales, RSS externos, Whisper o Docker en esta entrega; las pruebas locales cubren validación y render de demo. Revisar versiones/modelos y disponibilidad de feeds antes de producción.

Referencias oficiales:
- https://support.tiktok.com/en/business-and-creator/creator-rewards-program/how-is-the-creator-rewards-program-different-from-the-tiktok-creator-fund
- https://support.tiktok.com/en/using-tiktok/creating-videos/ai-generated-content
- https://developers.tiktok.com/docs/en/content-sharing-guidelines
- https://developers.google.com/youtube/terms/developer-policies/
