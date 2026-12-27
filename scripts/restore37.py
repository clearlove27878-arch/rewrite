"""Restore the exact UTF-8 reader extract. Never replaces a user file."""
from pathlib import Path
import argparse,json
from review import verify
def main():
    p=argparse.ArgumentParser(description='还原未删节的抽取正文')
    for key in ('candidate','log','destination'):p.add_argument(key,type=Path)
    a=p.parse_args();verify()
    from trim37 import restore
    source=restore(a.candidate.read_text('utf-8-sig'),json.loads(a.log.read_text('utf-8-sig')))
    with a.destination.open('x',encoding='utf8',newline='\n') as f:f.write(source)
    print('还原校验通过　'+str(a.destination))
if __name__=='__main__':main()
