import sys,json
from pathlib import Path as P
i=int(sys.argv[1]);work=P.cwd();o=work/'out'/sys.argv[2];m=work/'modules';g=json.load(open('config/techpack.json'))[i]
print('M='+str(m/g['path']))
print('MO='+str(o/'phase-3'/str(i)))
print('KERNEL_SRC='+str(work/'common'))
print('KBUILD_EXTRA_SYMBOLS='+str(o/'batch-e2/Module.symvers'))
for arg in g['command'][6:]:
 if '=' in arg and not arg.startswith(('KBUILD_EXTRA_SYMBOLS','M=','MO=','KERNEL_SRC=')):
  print(arg.replace('<MODULES_SRC>',str(m)).replace('<KERNEL_SRC>',str(work/'common')))
