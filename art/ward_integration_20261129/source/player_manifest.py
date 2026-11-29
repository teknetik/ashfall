"""Byte, mode and symlink identity for a complete Linux player directory."""
from pathlib import Path
import hashlib,json,stat,sys

def manifest(root):
 root=Path(root).resolve();entries=[]
 for p in sorted(root.rglob('*')):
  if p.is_dir() and not p.is_symlink():continue
  row={'path':p.relative_to(root).as_posix(),'mode':stat.S_IMODE(p.lstat().st_mode)}
  if p.is_symlink():row['link']=str(p.readlink())
  else:row.update(bytes=p.stat().st_size,sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest())
  entries.append(row)
 return {'root':str(root),'files':len(entries),'bytes':sum(x.get('bytes',0) for x in entries),'entries':entries}

if __name__=='__main__':
 result=manifest(sys.argv[1]);Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='entries'}))
 if len(sys.argv)>3:
  expected=json.loads(Path(sys.argv[3]).read_text());assert result['entries']==expected['entries'],'Package byte/mode/link identity differs'
  print('ALL FILES VERIFIED')
