import faulthandler, runpy, sys
source,out=sys.argv[sys.argv.index('--')+1:]
sys.argv=[source,'--',out]
sys.stdout.reconfigure(line_buffering=True)
faulthandler.dump_traceback_later(180,repeat=True)
runpy.run_path(source,run_name='__main__')
faulthandler.cancel_dump_traceback_later()
