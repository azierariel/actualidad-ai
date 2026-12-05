import argparse, hashlib
from pathlib import Path
from . import core

def main():
    p=argparse.ArgumentParser(prog='actualidad'); sub=p.add_subparsers(dest='cmd',required=True)
    q=sub.add_parser('discover'); q.add_argument('--feeds',required=True); q.add_argument('--hours',type=int,default=48); q.add_argument('--out',required=True)
    q=sub.add_parser('youtube'); q.add_argument('query'); q.add_argument('--out',required=True)
    q=sub.add_parser('transcribe'); q.add_argument('file'); q.add_argument('--out',required=True); q.add_argument('--model',default='small')
    q=sub.add_parser('plan'); q.add_argument('--topic',required=True); q.add_argument('--sources',required=True); q.add_argument('--clips'); q.add_argument('--out',required=True)
    q=sub.add_parser('render'); q.add_argument('draft'); q.add_argument('--out',required=True); q.add_argument('--offline',action='store_true'); q.add_argument('--small',action='store_true')
    q=sub.add_parser('approve'); q.add_argument('folder'); q.add_argument('--confirm-facts-rights-originality-label-quality',action='store_true')
    q=sub.add_parser('daily'); q.add_argument('--feeds',required=True); q.add_argument('--out',required=True); q.add_argument('--clips'); q.add_argument('--small',action='store_true')
    a=p.parse_args()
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
        elif a.cmd=='transcribe':
            from faster_whisper import WhisperModel
            model=WhisperModel(a.model,device='cpu',compute_type='int8'); segments,info=model.transcribe(a.file,word_timestamps=True,vad_filter=True)
            core.write_json(a.out,[{'start':s.start,'end':s.end,'text':s.text.strip()} for s in segments])
        elif a.cmd=='plan': core.write_json(a.out,core.plan(a.topic,core.read_json(a.sources),core.read_json(a.clips) if a.clips else []))
        elif a.cmd=='render': print(core.render(core.read_json(a.draft),a.out,a.offline,a.small))
        elif a.cmd=='approve':
            if not a.confirm_facts_rights_originality_label_quality: raise ValueError('Review the video and sources, then explicitly confirm all checks')
            folder=Path(a.folder); review=core.read_json(folder/'review.json'); video=folder/'video.mp4'
            if review['demo']: raise ValueError('Offline demo cannot be approved for publication')
            if hashlib.sha256(video.read_bytes()).hexdigest()!=review['video_sha256']: raise ValueError('Video modified since rendering')
            if not core.MIN_SECONDS<=core.duration(video)<=core.MAX_SECONDS: raise ValueError('Invalid duration')
            review['checks']={k:True for k in review['checks']}; review['approved']=True; core.write_json(folder/'review.json',review); print('Ready for manual upload; enable AI disclosure if required in TikTok.')
    except (ValueError,RuntimeError,KeyError,OSError) as exc:
        p.exit(1,f'Error: {exc}\n')
if __name__=='__main__': main()
