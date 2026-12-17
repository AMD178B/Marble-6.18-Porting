"""Build the two Marble variants locally using the Phase 2 subsystem recipes."""
from pathlib import Path
import os,subprocess as sp,sys,re
v=sys.argv[1]
if v != 'rootless': raise SystemExit('rootless only')
root=Path.cwd()
o=root/'out'/v/'diag-v3.25'
l=root/'logs/phase-3/rootless-diag-v3.25/build-release'
l.mkdir(exist_ok=True,parents=True)
# Isolate OOT targets from the older partial Kconfig of the Phase 2 builds.
fresh = os.environ.get('MARBLE_OOT', '')
assert not fresh or re.fullmatch('[a-z0-9-]+',fresh)
scripts=l/('recipe-'+fresh if fresh else 'recipe')
scripts.mkdir(exist_ok=True)
for n in ['batch-b.sh','batch-c.sh','batch-d.sh','batch-e1.sh','batch-e2.sh','batch-e2-args.py']:
 s=Path(n).read_text().replace('out/rootless','out/'+v+'/diag-v3.25').replace('marble_rootless_defconfig','olddefconfig')
 s=s.replace('cd "$(dirname "$0")"','cd "$MARBLE_PHASE3_ROOT"')
 s=s.replace('logs/batch-e2','logs/phase-3/rootless-diag-v3.25/build-release')
 s=re.sub(r'bash (batch-[a-z0-9]+\.sh)',r'bash "$MARBLE_RECIPE/\1"',s)
 s=s.replace('python3 batch-e2-args.py','python3 "$MARBLE_RECIPE/batch-e2-args.py"')
 if n=='batch-e1.sh':
  s=s.replace('module_group kgsl ', 'module_group kgsl-phase3 ').replace('{kgsl,dsp,','{kgsl-phase3,dsp,')
 if n=='batch-c.sh':s=s.replace('build providers "\x24{targets[@]}"','build providers modules marble/ukee.dtb marble/marble-sm7475-pm8008-diag.dtbo')
 if n=='batch-e2.sh':
  s=s[:s.index('python3 verify-batch-b.py --e2')]+'''cat "$o/batch-e1/Module.symvers" "$u"/{14,15,9,{16..26}}/Module.symvers > "$u/Module.symvers"
for idx in 12 13; do
    python3 phase3/extra-args.py "$idx" "$MARBLE_VARIANT" > "$l/m$idx.args"
    mapfile -t opts < "$l/m$idx.args"
    log="$l/m$idx-final-$(date +%s).log"
    rc=0
    make -C "$work/common" ARCH=arm64 LLVM=1 O="$o" -j14 -Otarget "\x24{opts[@]}" modules > "$log" 2>&1 || rc=$?
    echo "$log exit=$rc" |tee -a "$l/results"
    if ((rc)); then tail -30 "$log"; exit "$rc"; fi
done
'''
 s=s.replace('python3 phase3/extra-args.py','python3 "$MARBLE_RECIPE/extra-args.py"')
 if fresh:
  base='phase-3/'+fresh+'/'
  s=s.replace('$o/batch-', '$o/'+base+'batch-')
  s=s.replace('out / "batch-', 'out / "'+base+'batch-')
  s=s.replace('python3 phase3/extra-args.py', 'python3 "$MARBLE_RECIPE/extra-args.py"')
 (scripts/n).write_text(s)
extra=Path('phase3/extra-args.py').read_text()
extra=extra.replace("o=work/'out'/sys.argv[2]", "o=work/'out'/sys.argv[2]/'diag-v3.25'")
if fresh:
 extra=extra.replace("o/'batch-e2/Module.symvers'", "o/'"+base+"batch-e2/Module.symvers'")
 extra=extra.replace("o/'phase-3'/str(i)", "o/'"+base+"'/str(i)")
(scripts/'extra-args.py').write_text(extra)
if 'CONFIG_ARM64_4K_PAGES=y' not in (o/'.config').read_text().splitlines(): raise SystemExit('4K required')
env=dict(os.environ,MARBLE_PHASE3_ROOT=str(root),MARBLE_RECIPE=str(scripts),MARBLE_VARIANT=v,MARBLE_E2_REFRESH='1')
sp.run(['bash',scripts/'batch-e2.sh'],check=True,env=env)
