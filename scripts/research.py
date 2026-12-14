"""YouTube evidence workspace. Python stdlib; yt-dlp/ffmpeg optional executables."""
import argparse, datetime as dt, html, importlib.util, json, os, re, shutil, subprocess, sys
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parents[1]
KB = ROOT / 'knowledge'

def save(p, obj):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + '.tmp')
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp.replace(p)

def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))

def now():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat(timespec='seconds')

def vid(url):
    if re.fullmatch(r'[A-Za-z0-9_-]{11}', url): return url
    u = urlparse(url)
    if u.hostname not in ('youtube.com','www.youtube.com','m.youtube.com','youtu.be'):
        raise ValueError('Only YouTube video URLs are supported')
    v = u.path.strip('/') if u.hostname == 'youtu.be' else parse_qs(u.query).get('v',[''])[0]
    if not v and u.path.startswith(('/shorts/','/live/')): v = u.path.split('/')[2]
    if not re.fullmatch(r'[A-Za-z0-9_-]{11}',v): raise ValueError('Invalid video ID')
    return v

def youtube(url):
    u=urlparse(url)
    if u.scheme!='https' or u.hostname not in ('youtube.com','www.youtube.com','m.youtube.com'):
        raise ValueError('Expected HTTPS YouTube channel URL')
    return url.rstrip('/')

def ego_path():
    found=shutil.which('ego-browser')
    if found:return found
    for root in [os.environ.get('ProgramFiles','C:/Program Files'), os.environ.get('LOCALAPPDATA','')]:
        p=Path(root)/'Citro Labs/ego lite/Application'
        if p.exists():
            matches=sorted(p.glob('*/ego-browser.exe'),key=lambda x:x.stat().st_mtime,reverse=True)
            if matches:return str(matches[0])
    return None

def ytdlp(args):
    if not importlib.util.find_spec('yt_dlp'): raise RuntimeError('Missing yt-dlp: install into a project venv or use ego browser')
    r=subprocess.run([sys.executable,'-m','yt_dlp',*args],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=600)
    if r.returncode:raise RuntimeError(r.stderr[-2500:])
    return r.stdout

def ffmpeg_path():
    exe=shutil.which('ffmpeg')
    if not exe and importlib.util.find_spec('imageio_ffmpeg'):
        import imageio_ffmpeg
        exe=imageio_ffmpeg.get_ffmpeg_exe()
    return exe

def channel(a):
    p=Path(a.channel).resolve()
    if not (p/'channel.json').exists():raise ValueError('Not a channel workspace')
    return p

def merge_catalog(p, entries, source, coverage):
    old=read(p/'catalog.json') if (p/'catalog.json').exists() else {'videos':[]}
    items={x['id']:x for x in old['videos']}
    for x in entries:
        ident=x.get('id') or vid(x['url'])
        if not re.fullmatch(r'[A-Za-z0-9_-]{11}',ident):continue
        items[ident]={**items.get(ident,{}),**x,'id':ident,'url':f'https://www.youtube.com/watch?v={ident}','observed_at':now()}
    save(p/'catalog.json',{'updated_at':now(),'source':source,'coverage':coverage,'videos':list(items.values())})

def transcript_from_json3(data):
    out=[]
    for e in data.get('events',[]):
        text=''.join(s.get('utf8','') for s in e.get('segs',[])).strip()
        if text:out.append({'start_s':e.get('tStartMs',0)/1000,'end_s':(e.get('tStartMs',0)+e.get('dDurationMs',0))/1000,'text':text})
    return out

def checks(p):
    errors=[]; evidence={}
    for path in (p/'videos').glob('*/analysis.json'):
        a=read(path); ident=a.get('video_id')
        if ident!=path.parent.name:errors.append(f'{path}: video ID mismatch')
        if not a.get('coverage'):errors.append(f'{ident}: missing review coverage')
        for e in a.get('evidence',[]):
            key=f"{ident}:{e.get('id')}"
            if key in evidence:errors.append(f'{key}: duplicate evidence')
            evidence[key]=(a,e,path.parent)
            start=e.get('start_s');end=e.get('end_s')
            if not isinstance(start,(int,float)) or not isinstance(end,(int,float)) or start<0 or end<start:errors.append(f'{key}: invalid timestamps')
            if e.get('kind') not in ('visual','transcript','description','user_summary'):errors.append(f'{key}: invalid kind')
            if not e.get('claim'):errors.append(f'{key}: missing claim')
            if e.get('kind') in ('visual','transcript'):
                flag='visual_reviewed' if e['kind']=='visual' else 'transcript_reviewed'
                if not a.get(flag):errors.append(f'{key}: review not confirmed')
                src=(path.parent/str(e.get('source',''))).resolve()
                if not src.is_relative_to(path.parent.resolve()) or not src.is_file():errors.append(f'{key}: missing/local source outside video directory')
    if not (p/'report.json').exists():return errors+['Missing report.json'],evidence
    report=read(p/'report.json')
    for field in ('as_of','scope','profile'):
        if not report.get(field):errors.append('Missing report '+field)
    for item in report.get('findings',[])+report.get('matches',[]):
        refs=item.get('evidence_refs',[])
        if not refs:errors.append('Uncited report conclusion: '+str(item))
        for ref in refs:
            if ref not in evidence:errors.append('Unknown evidence '+ref)
    return errors,evidence

def main():
    ap=argparse.ArgumentParser();sub=ap.add_subparsers(dest='cmd',required=True)
    sub.add_parser('doctor')
    z=sub.add_parser('init');z.add_argument('--url',required=True);z.add_argument('--name',required=True)
    z=sub.add_parser('search');z.add_argument('--query',required=True)
    for name in ('catalog','import-catalog','acquire','frame','validate','render'):
        z=sub.add_parser(name);z.add_argument('--channel',required=True)
        if name=='catalog':z.add_argument('--limit',type=int,default=40)
        if name=='import-catalog':z.add_argument('--file',required=True)
        if name=='acquire':z.add_argument('--video',required=True);z.add_argument('--media',action='store_true');z.add_argument('--languages',default='en.*,zh.*')
        if name=='frame':z.add_argument('--id',required=True);z.add_argument('--seconds',type=float,required=True)
    a=ap.parse_args()
    if a.cmd=='doctor':
        print(json.dumps({'python':sys.executable,'ego':ego_path(),'yt_dlp':bool(importlib.util.find_spec('yt_dlp')),'ffmpeg':ffmpeg_path(),'knowledge':str(KB)},ensure_ascii=False));return
    if a.cmd=='init':
        url=youtube(a.url);key=re.sub(r'[^A-Za-z0-9_-]','_',urlparse(url).path.strip('/').removesuffix('/videos'))[:80]
        p=KB/'youtube'/key
        if (p/'channel.json').exists():print(p);return
        save(p/'channel.json',{'platform':'youtube','name':a.name,'url':url,'channel_id':None,'created_at':now()});(p/'videos').mkdir(exist_ok=True);print(p);return
    if a.cmd=='search':
        for path in KB.glob('youtube/*/channel.json'):
            content=path.read_text(encoding='utf-8')
            if a.query.casefold() in content.casefold() or any(a.query.casefold() in f.read_text(encoding='utf-8').casefold() for f in path.parent.glob('report.json')):print(path.parent)
        return
    p=channel(a)
    if a.cmd=='catalog':
        u=read(p/'channel.json')['url'];u=re.sub(r'/(videos|shorts|streams)$','',u)+'/videos'
        raw=ytdlp(['--flat-playlist','--playlist-end',str(a.limit),'--dump-single-json','--skip-download',u]);data=json.loads(raw)
        save(p/'catalog-source.json',data);merge_catalog(p,[x for x in data.get('entries',[]) if x],'yt-dlp','Recent videos tab, limited sample');print('Catalog saved')
    elif a.cmd=='import-catalog':
        d=read(a.file);merge_catalog(p,d['videos'],'ego-browser',d.get('coverage','Observed DOM only'));print('Catalog merged')
    elif a.cmd=='acquire':
        ident=vid(a.video);v=p/'videos'/ident;v.mkdir(parents=True,exist_ok=True)
        try:
            raw=ytdlp(['--no-playlist','--dump-single-json','--skip-download',f'https://www.youtube.com/watch?v={ident}']);meta=json.loads(raw);save(v/'metadata.json',meta)
            args=['--no-playlist','--write-subs','--write-auto-subs','--sub-langs',a.languages,'--sub-format','json3','--write-info-json','-o',str(v/'media.%(ext)s')]
            args+=['-f','b[height<=480]/worst'] if a.media else ['--skip-download']
            ytdlp(args+[f'https://www.youtube.com/watch?v={ident}'])
            tracks=sorted(v.glob('media.*.json3'));chosen=next((x for x in tracks if '.en.' in x.name),tracks[0] if tracks else None)
            if chosen:
                segments=transcript_from_json3(read(chosen));lang=chosen.name[len('media.'):-len('.json3')]
                origin='manual' if lang in (meta.get('subtitles') or {}) else 'automatic'
                save(v/'transcript.json',{'source':chosen.name,'caption_type':origin,'language':lang,'segments':segments})
            save(v/'acquisition.json',{'acquired_at':now(),'metadata':True,'transcript':bool(chosen),'media':a.media,'analysis_complete':False});print(v)
        except Exception as ex:
            save(v/'acquisition-error.json',{'at':now(),'error':str(ex)});raise
    elif a.cmd=='frame':
        ident=vid(a.id);v=p/'videos'/ident
        media=next((x for x in v.glob('media.*') if x.suffix in ('.mp4','.webm','.mkv')),None)
        ff=ffmpeg_path()
        if not ff or not media:raise RuntimeError('Need ffmpeg and downloaded media; ego screenshot is an alternative')
        if a.seconds<0:raise ValueError('Negative timestamp')
        out=v/'frames'/f'{a.seconds:g}.jpg';out.parent.mkdir(exist_ok=True)
        subprocess.run([ff,'-y','-ss',str(a.seconds),'-i',str(media),'-frames:v','1',str(out)],check=True,capture_output=True);print(out)
    elif a.cmd in ('validate','render'):
        errors,evidence=checks(p)
        if errors:raise ValueError('\n'.join(errors))
        if a.cmd=='validate':print(f'Validated {len(evidence)} evidence records');return
        report=read(p/'report.json');c=read(p/'channel.json')
        if (p/'report.md').exists():
            history=p/'history'/now().replace(':','-');history.mkdir(parents=True,exist_ok=True)
            for file in ('report.md','report.html'):shutil.copy2(p/file,history/file)
        lines=[f"# {c['name']}｜红人视频分析",f"日期：{report['as_of']}",f"范围：{report['scope']}",report['profile'],'## 主要发现']
        def refs(item):
            return ' '.join(f"[{r}](https://www.youtube.com/watch?v={r.split(':')[0]}&t={int(evidence[r][1]['start_s'])}s)" for r in item.get('evidence_refs',[]))
        for item in report.get('findings',[]):lines.append('- '+item['text']+' '+refs(item))
        lines.append('## 产品匹配')
        for item in report.get('matches',[]):
            lines.extend([f"### {item['sku']}：{item['decision']}",item['reason']+' '+refs(item),'组合：'+item.get('bundle','无')]);lines.extend('- 待确认：'+x for x in item.get('questions',[]))
        lines.append('## 视频证据')
        for ref,(a,e,v) in evidence.items():
            lines.extend([f"### {ref}",f"{e['start_s']}–{e['end_s']}秒｜{e['kind']}｜{e['claim']}",'观察范围：'+a.get('coverage','')])
            if e['kind']=='visual':lines.append('![]('+str((v/e['source']).relative_to(p)).replace('\\','/')+')')
        for title,field in [('指标与口径','metrics'),('合作记录','cooperation'),('待核问题','open_questions')]:
            lines.append('## '+title);lines.extend('- '+(json.dumps(x,ensure_ascii=False) if isinstance(x,dict) else x) for x in report.get(field,[]))
        md='\n\n'.join(lines);(p/'report.md').write_text(md,encoding='utf-8')
        blocks=[]
        for line in lines:
            if line.startswith('![]('):blocks.append('<img style="max-width:100%" src="'+html.escape(line[4:-1],quote=True)+'">');continue
            safe=html.escape(line)
            safe=re.sub(r'\[([^\]]+)\]\((https://www.youtube.com/[^)]+)\)',r'<a href="\2">\1</a>',safe)
            blocks.append('<p>'+safe+'</p>')
        (p/'report.html').write_text('<!doctype html><meta charset="utf-8"><title>'+html.escape(c['name'])+'</title><style>body{max-width:1000px;margin:32px auto;font:16px/1.7 system-ui;padding:20px}p{white-space:pre-wrap}</style>'+''.join(blocks),encoding='utf-8')
        index=[]
        for path in KB.glob('youtube/*/channel.json'):
            item=read(path);item['directory']=str(path.parent);item['report_available']=(path.parent/'report.json').exists();index.append(item)
        save(KB/'index.json',index);print(p/'report.html')

if __name__=='__main__':
    try:main()
    except Exception as ex:print(str(ex),file=sys.stderr);sys.exit(1)
