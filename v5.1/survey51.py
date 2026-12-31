from pathlib import Path
import sys
sys.path.insert(0,'v5.0')
import streets
BASE='cfd1d7cd0449a42075ab5ab41272dce9ae1f3f6a9425745069599bf14f42e736'
if __name__=='__main__':
 streets.BASE=BASE
 streets.run(Path(sys.argv[1]),Path(sys.argv[2]))
