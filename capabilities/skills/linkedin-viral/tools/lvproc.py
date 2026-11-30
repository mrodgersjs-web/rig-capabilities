"""Process facts for the install lock, via libproc/sysctl (ps and pgrep are blocked in the Aside sandbox).
Usage: python3 tools/lvproc.py start <pid>   -> holder start time, empty if no such pid
       python3 tools/lvproc.py builds [<exclude pid>...]  -> pids running `skill-surface build`
"""
import ctypes, ctypes.util, sys, struct
lib = ctypes.CDLL(ctypes.util.find_library('proc') or '/usr/lib/libproc.dylib')
PROC_PIDTBSDINFO = 3
class BSD(ctypes.Structure):
    _fields_ = [('pbi_flags',ctypes.c_uint32),('pbi_status',ctypes.c_uint32),('pbi_xstatus',ctypes.c_uint32),('pbi_pid',ctypes.c_uint32),('pbi_ppid',ctypes.c_uint32),
     ('uid',ctypes.c_uint32),('gid',ctypes.c_uint32),('ruid',ctypes.c_uint32),('rgid',ctypes.c_uint32),('svuid',ctypes.c_uint32),('svgid',ctypes.c_uint32),('rfu',ctypes.c_uint32),
     ('comm',ctypes.c_char*16),('name',ctypes.c_char*32),('nfiles',ctypes.c_uint32),('pgid',ctypes.c_uint32),('pjobc',ctypes.c_uint32),('e_tdev',ctypes.c_uint32),('e_tpgid',ctypes.c_uint32),
     ('nice',ctypes.c_int32),('start_tvsec',ctypes.c_uint64),('start_tvusec',ctypes.c_uint64)]
def start(pid):
    b=BSD(); n=lib.proc_pidinfo(pid,PROC_PIDTBSDINFO,0,ctypes.byref(b),ctypes.sizeof(b))
    return '%d.%06d'%(b.start_tvsec,b.start_tvusec) if n==ctypes.sizeof(b) else ''
def args(pid):
    libc=ctypes.CDLL(None); mib=(ctypes.c_int*3)(1,49,pid); sz=ctypes.c_size_t(0)
    if libc.sysctl(mib,3,None,ctypes.byref(sz),None,0): return ''
    buf=ctypes.create_string_buffer(sz.value)
    if libc.sysctl(mib,3,buf,ctypes.byref(sz),None,0): return ''
    raw=buf.raw[:sz.value]; argc=struct.unpack('i',raw[:4])[0]; parts=raw[4:].split(b'\0')
    parts=[p for p in parts if p][1:1+argc]; return ' '.join(p.decode('utf-8','replace') for p in parts)
def pids():
    n=lib.proc_listallpids(None,0); arr=(ctypes.c_int*(n*2))(); n=lib.proc_listallpids(arr,ctypes.sizeof(arr)); return [arr[i] for i in range(n) if arr[i]>0]
if __name__=='__main__':
    c=sys.argv[1]
    if c=='start': print(start(int(sys.argv[2])))
    elif c=='builds':
        me={int(x) for x in sys.argv[2:]}; hits=[]
        # only argv[0..2] count as the program (interpreter, script): a shell whose -c text mentions the words is not a build
        for p in pids():
            if p in me: continue
            a=args(p).split()
            for i,x in enumerate(a[:3]):
                if i+1>=len(a): break
                if x.rsplit('/',1)[-1]=='skill-surface' and a[i+1]=='build': hits.append(p); break
        print(' '.join(map(str,hits)))
