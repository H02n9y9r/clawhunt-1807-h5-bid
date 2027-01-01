"""Local launcher; package cache and SQLite stay inside this delivery."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.cache'/'python'))
sys.path.insert(0,str(ROOT/'backend'))
if __name__=='__main__':
    import uvicorn
    uvicorn.run('app:app',host='127.0.0.1',port=int(sys.argv[1]) if len(sys.argv)>1 else 8187,log_level='warning')
