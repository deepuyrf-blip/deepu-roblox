"""Plan many independent scripts locally without copying a media library per draft."""
import argparse
import json
from pathlib import Path
import re
from design import design,project,project_history,history_path,digest,lines_of
from direct import compile_plan,frames,load,write,require
from design import draft_clock
from scene_prompts import sheet

def slug(value):
    require(isinstance(value,str) and re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}',value),
            'Use a unique ID of 1–80 letters, digits, underscores or hyphens')
    return value

def plan_many(path,dest,history,save=False):
    """Each JSONL record is isolated. Failed rows never enter history or overwrite a draft."""
    dest=Path(dest).expanduser().resolve()
    require(not dest.exists() and not dest.is_relative_to(Path(__file__).resolve().parent),
            'Use a new slate folder outside the template')
    seen=set()
    report=dict(scope='Local proposals with an illustrative clock. Review each script and align the original recording.',
                planned=0,failed=0,rows=[])
    with Path(path).open(encoding='utf-8-sig') as src,project_history(history,save) as entries:
        dest.mkdir(parents=True)
        for line,raw in enumerate(src,1):
            if not raw.strip():continue
            row={'line':line}
            try:
                request=json.loads(raw)
                require(isinstance(request,dict),'Expected one object per line')
                key=row['id']=slug(request['id'])
                require(key.casefold() not in seen,'Duplicate ID')
                seen.add(key.casefold())
                brief=request['brief']
                require(isinstance(brief,(str,dict)),'brief: script text or a JSON brief')
                story,profile=design(brief,entries,request.get('take',1),request.get('series',''))
                lines=[r['text'] for r in lines_of(brief)]
                require(lines==[b['line'] for b in story['beats']],'Source lines changed')
                prompts,missing=sheet(story)
                times=draft_clock(story)
                plan=compile_plan(story,times)
                require(sum(1 for _ in frames(story,plan))==plan['frames'],'Missing frame rows')
                draft=dict(story=story,direction=profile,source_lines=lines)
                row.update(status='draft',digest=digest(draft),lines=len(lines),words=len(plan['words']),
                           prompts='prompts-'+key+'.md',prompts_to_write=missing,
                           lead=profile['lead'],hero_look=profile['hero_look'],
                           opening=[plan['shots'][0]['camera'],plan['shots'][0]['move']],shots=len(plan['shots']),
                           review=profile['manual_checks']+plan['review'],needs_direction=plan['needs_direction'])
            except (ValueError,KeyError,TypeError,IndexError,AttributeError,OverflowError) as e:
                report['failed']+=1
                row.update(status='error',error=str(e))
            else:
                (dest/row['prompts']).write_text(prompts,encoding='utf8')
                write(dest/('draft-'+key+'.json'),draft)
                entries.append(profile)
                report['planned']+=1
            report['rows'].append(row)
        require(report['rows'],'No stories found')
        write(dest/'index.json',report)
    return report

def select(folder,key,dest):
    key=slug(key)
    folder=Path(folder)
    row=next((r for r in load(folder/'index.json')['rows']
              if r.get('id')==key and r['status']=='draft'),None)
    require(row,'No draft with this ID')
    d=load(folder/('draft-'+key+'.json'))
    require(digest(d)==row['digest'],'Draft changed after planning. Review the changes in a fresh slate.')
    return project(dest,d['story'],d['direction'],d['source_lines'])

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    commands=ap.add_subparsers(dest='command',required=True)
    batch=commands.add_parser('plan')
    batch.add_argument('input',type=Path)
    batch.add_argument('folder',type=Path)
    batch.add_argument('--history',type=Path,default=history_path())
    batch.add_argument('--reserve',action='store_true')
    pick=commands.add_parser('select')
    pick.add_argument('folder',type=Path)
    pick.add_argument('id')
    pick.add_argument('--project',type=Path,required=True)
    args=ap.parse_args()
    if args.command=='plan':
        report=plan_many(args.input,args.folder,args.history,args.reserve)
        print('Drafts:',report['planned'],'Errors:',report['failed'],'Review:',args.folder/'index.json')
        if report['failed']:raise SystemExit(1)
    else:print('Selected:',select(args.folder,args.id,args.project))
