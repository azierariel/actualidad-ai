import argparse, hashlib, sys
from pathlib import Path
from . import clip, core


def publish_tiktok(video, caption=None, ai_generated=False, *, editorial_caption=False):
    from .tiktok import queue_video

    expected_sha256 = None
    if editorial_caption:
        plan = core.read_json(video.with_suffix('.montaje.json'))
        review = plan['editorial_review']
        caption = review.get('caption')
        if review.get('approved') is not True or review.get('issues') != [] or not caption:
            raise ValueError('El corto necesita aprobación editorial y una descripción para Buffer.')
        expected_sha256 = plan.get('video_sha256')
        if not expected_sha256:
            raise ValueError('El manifiesto no identifica el MP4 aprobado.')
    post, receipt = queue_video(video, caption, ai_generated, expected_sha256=expected_sha256)
    print(f"Enviado a la cola automática de TikTok en Buffer: {post['id']} "
          f"({post['dueAt'] or 'hora pendiente'}). Comprobante: {receipt}")


def main():
    argv = sys.argv[1:]
    if argv and argv[0].lower().startswith(('https://', 'http://')):
        argv = ['clip', *argv]
    p=argparse.ArgumentParser(prog='actualidad', description="Crea un corto con actualidad 'URL_DEL_VIDEO'.")
    sub=p.add_subparsers(dest='cmd',required=True)
    q=sub.add_parser('discover'); q.add_argument('--feeds',required=True); q.add_argument('--hours',type=int,default=48); q.add_argument('--out',required=True)
    q=sub.add_parser('youtube'); q.add_argument('query'); q.add_argument('--out',required=True)
    q=sub.add_parser('buscar-corto', help='Busca en un canal autorizado de YouTube y genera un borrador de corto')
    q.add_argument('query')
    q.add_argument('--channel', required=True, help='ID UC… de un canal con permiso de reutilización')
    q.add_argument('--creative-commons-only', action='store_true',
                   help='Solo considera videos que YouTube identifica como Creative Commons')
    q.add_argument('--out', type=Path, default=Path('work'), help='Carpeta para los candidatos y el MP4')
    q.add_argument('--editor-model', help='Modelo con visión de OpenCode (proveedor/modelo)')
    q.add_argument('--confirm-publish', action='store_true',
                   help='Encola un corto tras la aprobación del revisor editorial')
    q=sub.add_parser('trends', help='Consulta tendencias de X por ubicación')
    q.add_argument('--woeid', type=int, default=1, help='Identificador de ubicación (1: mundial)')
    q.add_argument('--limit', type=int, default=20, help='Cantidad de tendencias (1–50)')
    q.add_argument('--out', required=True, help='Archivo JSON de salida')
    q=sub.add_parser('transcribe'); q.add_argument('file'); q.add_argument('--out',required=True); q.add_argument('--model',default='small')
    q=sub.add_parser('clip', help='Recorta y subtitula un video de YouTube o X')
    q.add_argument('url')
    q.add_argument('--start', type=float, help='Segundo inicial de un recorte corrido (si se omite, monta automáticamente)')
    q.add_argument('--duration', type=float, default=clip.MAX_CLIP_SECONDS,
                   help='Duración máxima en segundos, mayor a 60 y hasta 90 (por defecto: %(default)s)')
    q.add_argument('--title', help='Texto del zócalo (título del video si se omite)')
    q.add_argument('--out', help='Archivo MP4 de salida (por defecto: work/corto-<id>.mp4)')
    q.add_argument('--source-dir', type=Path, help='Carpeta con la descarga y sus metadatos')
    q.add_argument('--editor-model', help='Modelo con visión de OpenCode (proveedor/modelo)')
    q.add_argument('--confirm-publish', action='store_true',
                   help='Confirma que tienes derechos y quieres encolar el corto automáticamente en TikTok')
    q.add_argument('--caption', help='Texto para TikTok (por defecto: título y hashtags del canal)')
    q=sub.add_parser('publish-tiktok', help='Envía un MP4 a la cola automática de TikTok en Buffer')
    q.add_argument('video', type=Path)
    description = q.add_mutually_exclusive_group(required=True)
    description.add_argument('--caption', help='Texto de la publicación')
    description.add_argument('--editorial-caption', action='store_true',
                             help='Usa la descripción del manifiesto del corto aprobado por OpenCode')
    q.add_argument('--ai-generated', action='store_true', help='Activa la etiqueta de contenido generado con IA')
    q.add_argument('--confirm-publish', action='store_true', required=True,
                   help='Confirma que revisaste el video, tienes derechos y quieres publicarlo')
    q=sub.add_parser('transformations', help='Genera y revisa cortos para @trafalgar_troglodyte')
    workflows = q.add_subparsers(dest='action', required=True)
    q = workflows.add_parser('generate', help='Genera borradores locales, sin contactar a Buffer')
    q.add_argument('--dry-run', action='store_true', help='Genera borradores sin publicar (también es el comportamiento por defecto)')
    q = workflows.add_parser('approve', help='Registra la revisión humana de un borrador')
    q.add_argument('video_id', help='ID de YouTube del borrador (nombre de su carpeta)')
    q.add_argument('--confirm-review', action='store_true', required=True,
                   help='Confirma que revisaste la imagen, el audio, los derechos, la descripción y la etiqueta de IA')
    q.add_argument('--ai-generated', action='store_true', help='El corto requiere la etiqueta de IA de TikTok')
    q = workflows.add_parser('publish', help='Encola un borrador aprobado en el canal de transformaciones')
    q.add_argument('video_id', help='ID de YouTube del borrador (nombre de su carpeta)')
    q.add_argument('--confirm-publish', action='store_true', required=True,
                   help='Confirma que quieres encolarlo en Buffer')
    q=sub.add_parser('plan'); q.add_argument('--topic',required=True); q.add_argument('--sources',required=True); q.add_argument('--clips'); q.add_argument('--out',required=True)
    q=sub.add_parser('render'); q.add_argument('draft'); q.add_argument('--out',required=True); q.add_argument('--offline',action='store_true'); q.add_argument('--small',action='store_true')
    q=sub.add_parser('approve'); q.add_argument('folder'); q.add_argument('--confirm-facts-rights-originality-label-quality',action='store_true')
    q=sub.add_parser('daily'); q.add_argument('--feeds',required=True); q.add_argument('--out',required=True); q.add_argument('--clips'); q.add_argument('--small',action='store_true')
    a=p.parse_args(argv)
    try:
        if a.cmd=='discover':
            items=core.discover(core.read_json(a.feeds),hours=a.hours); core.write_json(a.out,items); print(f'{len(items)} candidates: {a.out}')
        elif a.cmd=='daily':
            folder=Path(a.out); folder.mkdir(parents=True,exist_ok=True)
            sources=core.discover(core.read_json(a.feeds)); core.write_json(folder/'candidates.json',sources)
            topic,selected=core.select_topic(sources); core.write_json(folder/'sources.json',selected)
            if core.os.getenv('YOUTUBE_API_KEY'):
                core.write_json(folder/'youtube.json',core.youtube(topic))
            draft=core.plan(topic,selected,core.read_json(a.clips) if a.clips else []); core.write_json(folder/'draft.json',draft)
            print(core.render(draft,folder,small=a.small))
        elif a.cmd=='youtube': core.write_json(a.out,core.youtube(a.query))
        elif a.cmd=='buscar-corto':
            if a.confirm_publish and not a.editor_model:
                raise ValueError('--confirm-publish requiere --editor-model.')
            candidates = core.youtube_clip_candidates(
                a.query, a.channel, creative_commons_only=a.creative_commons_only,
            )
            for candidate in candidates:
                candidate['output'] = f"corto-{core.source_id(candidate['url'])}.mp4"
            core.write_json(a.out / 'youtube-candidatos.json', candidates)
            failures = 0
            for candidate in candidates:
                output = a.out / candidate['output']
                if output.exists() and not a.confirm_publish:
                    continue
                if a.confirm_publish and any(a.out.glob(f'{output.stem}.*.tiktok.json')):
                    continue
                if not output.exists():
                    try:
                        clip.make_clip(
                            candidate['url'], None, None, output, overwrite=False, editor_model=a.editor_model,
                        )
                    except (ValueError, RuntimeError) as exc:
                        if not a.confirm_publish:
                            raise
                        print(f"{candidate['url']}: {exc}", file=sys.stderr)
                        failures += 1
                        if failures == 3:
                            raise ValueError('Ninguno de los tres candidatos superó el montaje y la revisión.') from exc
                        continue
                if a.confirm_publish:
                    publish_tiktok(output, editorial_caption=True)
                print(output.absolute())
                break
            else:
                raise ValueError('No hay más candidatos recientes, de más de 60 segundos y sin procesar en ese canal.')
        elif a.cmd=='trends':
            trends=core.x_trends(a.woeid, a.limit)
            core.write_json(a.out, trends)
            print(f"{len(trends['trends'])} tendencias de X: {a.out}")
        elif a.cmd=='transcribe':
            segments=core.transcribe(a.file,a.model)
            core.write_json(a.out,[{'start':s.start,'end':s.end,'text':s.text.strip()} for s in segments])
        elif a.cmd=='clip':
            if a.caption is not None and not a.confirm_publish:
                raise ValueError('--caption requiere --confirm-publish.')
            if a.editor_model is not None and a.confirm_publish:
                raise ValueError('Revisa el montaje editorial y luego usa publish-tiktok.')
            video, title, cuts, length = clip.make_clip(
                a.url, a.start, a.title, a.out, seconds=a.duration, overwrite=not a.confirm_publish,
                editor_model=a.editor_model, source_dir=a.source_dir,
            )
            spans = ', '.join(f'{start:.2f}–{end:.2f}' for start, end in cuts)
            label = 'Audio del original' if a.editor_model else 'Fragmentos del original'
            print(f'{label}: {spans} s. Duración final: {length:.2f} s.', file=sys.stderr)
            print(video)
            if a.confirm_publish:
                caption = a.caption if a.caption is not None else f'{title}\n\n#WarNews #GlobalSecurity #WorldNews'
                publish_tiktok(video, caption)
        elif a.cmd=='publish-tiktok':
            publish_tiktok(a.video, a.caption, a.ai_generated, editorial_caption=a.editorial_caption)
        elif a.cmd=='transformations':
            from . import transformations

            if a.action == 'generate':
                drafts = transformations.generate()
                if a.dry_run:
                    print('Dry-run: no se enviaron publicaciones.')
                for draft in drafts:
                    print(draft)
                print(f'{len(drafts)} borradores nuevos.')
            elif a.action == 'approve':
                print(f'Borrador aprobado: {transformations.approve(a.video_id, a.ai_generated)}')
            elif a.action == 'publish':
                post, receipt = transformations.publish(a.video_id)
                print(f"Encolado en Buffer: {post['id']} ({post['dueAt'] or 'hora pendiente'}). Comprobante: {receipt}")
        elif a.cmd=='plan': core.write_json(a.out,core.plan(a.topic,core.read_json(a.sources),core.read_json(a.clips) if a.clips else []))
        elif a.cmd=='render': print(core.render(core.read_json(a.draft),a.out,a.offline,a.small))
        elif a.cmd=='approve':
            if not a.confirm_facts_rights_originality_label_quality: raise ValueError('Review the video and sources, then explicitly confirm all checks')
            folder=Path(a.folder); review=core.read_json(folder/'review.json'); video=folder/'video.mp4'
            if review.get('workflow') == 'satisfying-transformations':
                raise ValueError('Usa transformations approve para aprobar este borrador.')
            if review['demo']: raise ValueError('Offline demo cannot be approved for publication')
            if hashlib.sha256(video.read_bytes()).hexdigest()!=review['video_sha256']: raise ValueError('Video modified since rendering')
            if not core.MIN_SECONDS<=core.duration(video)<=core.MAX_SECONDS: raise ValueError('Invalid duration')
            review['checks']={k:True for k in review['checks']}; review['approved']=True; core.write_json(folder/'review.json',review); print('Ready for manual upload; enable AI disclosure if required in TikTok.')
    except (ValueError,RuntimeError,KeyError,OSError) as exc:
        p.exit(1,f'Error: {exc}\n')
if __name__=='__main__': main()
