# Actualidad AI en el home server

## Acceso y configuración

Desde el entorno actual:

```bash
ssh -i ~/.ssh/actualidad_home_ed25519 -o IdentitiesOnly=yes \
  -o UserKnownHostsFile=/tmp/opencode/actualidad-home-known-hosts \
  -o StrictHostKeyChecking=yes oldroide@192.168.178.55
```

Si falta el registro de host, verificá la huella ED25519 antes de volver a registrarlo: `SHA256:kqeKcFO4n+Fdt9J+dTYhvLTVzhPVIgWmlGFli5JNdUY`.

- **Directorio:** `/home/oldroide/.local/share/actualidad-ai`. `project/` es una copia del código para construir Docker; no es un clon de Git.
- **Cron:** dispara `home-corto.sh --publish` a las 05:00, 12:00 y 19:00, hora local del servidor, y escribe en `cortos.log`. El script usa la imagen `actualidad-ai:home` y comparte el bloqueo `.lock` con las pruebas manuales.
- **Flujo:** compara noticias de Ucrania y de conflictos armados relacionados con Irán. Prioriza ataques con daños visibles y cambios del frente confirmados, y busca el video en YouTube sin filtrar por canal, licencia o duración mínima de un minuto. Kimi (`kimi-k3p1-pro#low`) vía Fireworks monta y revisa cortos de hasta 30 segundos. Los aprobados se encolan en TikTok vía Buffer. `posts/` guarda los cortos y los comprobantes, `previews/` guarda los borradores y `cache/` conserva los modelos de Whisper.
- **Configuración privada:** `.env` se queda en el servidor. Contiene `YOUTUBE_API_KEY`, `FIREWORKS_API_KEY`, `BUFFER_API_KEY` y `BUFFER_TIKTOK_CHANNEL_ID`.

El lanzador usa `examples/feeds-conflictos.json` de la imagen y guarda `investigacion.json` en su carpeta de salida. Si hay un `feeds-corto.json` junto a `home-corto.sh`, lo usa en su lugar. Podés comprobarlo con `--preview`.

## Cómo actualizar

1. Subí el commit a `main`. Usá `git archive <commit> .dockerignore Dockerfile pyproject.toml actualidad examples` para exportar ese código y extraelo en una carpeta temporal del servidor.
2. Construí el target `editorial` con una etiqueta candidata (por ejemplo, `actualidad-ai:home-<commit>`). Añadí `--label org.opencontainers.image.revision=<commit-completo>` para poder verificar la revisión instalada. Probá `docker run --rm --network none <imagen-candidata> buscar-corto --help` antes de activarla.
3. Con el bloqueo `.lock` tomado, sincronizá `project/` con el código que usaste para construir y activá la imagen con `docker tag <imagen-candidata> actualidad-ai:home`. Si cambiaste el lanzador, actualizá también la copia de `home-corto.sh` en el directorio principal; cron ejecuta esa copia.

Para comprobar la revisión activa y, si querés, generar un borrador local:

```bash
cd "$HOME/.local/share/actualidad-ai"
docker image inspect actualidad-ai:home --format '{{index .Config.Labels "org.opencontainers.image.revision"}}'
bash home-corto.sh --preview
```

`--preview` genera el corto sin enviarlo a Buffer. Usá `tail -n 50 cortos.log` para revisar las ejecuciones de cron.
