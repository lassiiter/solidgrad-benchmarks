from arcs import *
def screen(file):
    program=(d/(file+'.py')).read_text().replace('from frames import *','').replace('from placed import *','')
    program=program.replace('a=shape(raw.decode())',"""candidate,log=replace_chords(raw.decode())
                rec['count']=len(log)
                a=shape(candidate)""").replace('path.write_bytes(raw)',"""candidate,log=replace_chords(raw.decode())
            z['count']=len(log)
            path.write_text(candidate)""")
    exec(program,dict(globals()))
screen(sys.argv[1])
