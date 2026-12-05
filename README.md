# Actualidad AI

MVP en Python para producir noticias explicadas en español, con narración original, fuentes, fragmentos autorizados y video vertical de 65–90 segundos. El resultado es un borrador editorial, no una publicación automática ni una garantía de monetización.

## Inicio rápido (Linux)

```bash
sudo apt-get install ffmpeg espeak fonts-dejavu-core
python -m venv .venv
source .venv/bin/activate
pip install -e '.[test,transcribe]'
cp .env.example .env
actualidad render examples/demo.json --offline --small --out work/demo
pytest -q
```

La demo usa voz local eSpeak y referencias ficticias, sin credenciales ni internet. No se debe publicar. El modo normal exporta 1080×1920, H.264/AAC, 30 fps. Configura OPENAI_API_KEY y, opcionalmente, YOUTUBE_API_KEY en `.env`. Los modelos y la voz son configurables; las llamadas a las APIs son de pago según proveedor.

## Ejecución diaria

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

Solo usar el comando anterior después de la revisión. Subir manualmente desde https://www.tiktok.com/tiktokstudio y activar la etiqueta de IA cuando corresponda. La aprobación local no equivale a aprobación de TikTok. La publicación directa vía API requiere auditoría y no está destinada a herramientas de uso interno o privado; por eso no se incluye un bot de publicación.

## Docker

```bash
docker build -t actualidad-ai .
mkdir -p work
docker run --rm -v "$PWD/work:/app/work" actualidad-ai render examples/demo.json --offline --small --out work/demo
# Con claves: docker run --rm --env-file .env -v "$PWD/work:/app/work" actualidad-ai daily --feeds examples/feeds.json --out work/today
```

El Dockerfile instala la versión base, no Whisper (instalar extra `transcribe` si se necesita). Para fuentes o clips propios, montar los directorios correspondientes. Para automatizar, ejecutar `daily` mediante cron o un job de Cloud Run con credenciales en Secret Manager y un volumen o exportación persistente; no se incluye infraestructura desplegada ni programación activa.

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
