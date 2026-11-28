import faulthandler, sys, runpy
faulthandler.dump_traceback_later(120, exit=True)
runpy.run_path(r"D:/Programacao/BrassSouls/Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py", run_name="__main__")
