from pathlib import Path
import tempfile, subprocess as sp
src=Path(__file__).with_name("u").read_text()
assert '\r' not in src
def put(f,v):
 f.parent.mkdir(parents=True,exist_ok=True)
 f.write_text(v+'\n')
def make(p,host,opts,flags):
 def add(sub,v):put(p/sub,v)
 add('proc/self/mounts',f'/dev/block/dm-51 /data f2fs {opts} 0 0')
 add('sys/fs/f2fs/dm-51/stat/cp_status',flags)
 add('sys/class/typec/port0/data_role','[host] device' if host else 'host [device]')
 add('sys/class/typec/port0/power_role','[source] sink' if host else 'source [sink]')
 add('sys/bus/platform/devices/a600000.ssusb/mode','host' if host else 'peripheral')
 add('sys/class/udc/a600000.dwc3/state','not attached' if host else 'configured')
 add('sys/class/udc/a600000.dwc3/current_speed','unknown' if host else 'high-speed')
 for sub in ('sys/class/typec/port0-partner','sys/bus/platform/drivers/xhci-hcd','sys/bus/usb/devices','sys/block'):
  (p/sub).mkdir(parents=True,exist_ok=True)
 add('sys/devices/ufshc/block/sda/size','900000000')
 (p/'sys/block/sda').symlink_to(p/'sys/devices/ufshc/block/sda')
 if not host:return
 x=p/'sys/devices/dwc3/xhci-hcd.0.auto'
 b=x/'usb1/1-2/1-2:1.0/host0/target/block/sdg'
 put(b/'size','125829120')
 put(b/'sdg1/partition','1')
 put(x/'usb1/1-2/1-2:1.0/bInterfaceClass','08')
 (p/'sys/block/sdg').symlink_to(b)
 (p/'sys/bus/platform/drivers/xhci-hcd/xhci-hcd.0.auto').symlink_to(x)
 for dev in ['usb1','usb1/1-2','usb1/1-2/1-2:1.0']:
  (p/'sys/bus/usb/devices'/Path(dev).name).symlink_to(x/dev)
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp)
 make(t/'disk',True,'rw,checkpoint=disable:100,discard','1044')
 make(t/'pc',False,'rw,checkpoint_merge,discard','46')
 make(t/'bad',False,'rw,checkpoint=disable,discard','46')
 make(t/'unk',False,'rw,checkpoint=enable','not-hex')
 make(t/'hostonly',True,'rw,checkpoint=disable','1000')
 (t/'hostonly/sys/block/sdg').unlink()
 (t/'missing/proc/self').mkdir(parents=True)
 put(t/'missing/proc/self/mounts','rootfs / rootfs rw 0 0')
 script=src.replace('export PATH=/system/bin:/sbin:/vendor/bin:/system/xbin', '''export PATH=/usr/bin:/bin
sleep(){ if [ "$i" -eq 24 ]; then base=$other; fi; :; }''').replace('/sys/','$base/sys/').replace('/proc/self/mounts','$base/proc/self/mounts')
 tests=[('pc',[],['device/sink','xHCI:idle','OTG none','UDC configured high-speed','CP:ON','CP flag:ON hex:46']),
 ('disk',[],['host/source','xHCI:up','Hub:1 USB:1 Storage:1','OTG sdg 61440MiB p1','CP:OFF','CP flag:OFF hex:1044 NO-CP']),
 ('hostonly',[],['xHCI:up','Storage:1','OTG none','CP:OFF']),
 ('bad',[],['CP:OFF','CP flag:ON hex:46 MISMATCH']),
 ('unk',[],['CP flag:? hex:?']),('missing',[],['Type-C ?/?','OTG ?','UDC ?','/data unknown ? CP:?']),
 ('disk',['w'],['Seen TypeC-H:Y DWC-H:Y Src:Y','xHCI:Y MSC:Y PC-cfg:Y','Seen disk sdg 61440MiB p1','OTG none','UDC configured high-speed'])]
 for case,args,terms in tests:
  result=sp.run(['/bin/sh','-s',*args],input=script,text=True,capture_output=True,env={'base':str(t/case),'other':str(t/'pc')},timeout=20)
  out=result.stdout
  assert result.returncode==0 and not result.stderr,(case,result.stderr)
  assert (len(out.splitlines())<=18 if args else len(out.splitlines())==7) and max(map(len,out.splitlines()))<=32,out
  for term in terms: assert term in out,(term,out)
  print('PASS',case,args)
  if case=='disk':print(out)
 print('PASS 7/7')
 # Mock only the read-only V3.25 /proc stream. Never open host proc/sys paths.
 hw=src.replace('export PATH=/system/bin:/sbin:/vendor/bin:/system/xbin', '''export PATH=/usr/bin:/bin
sleep(){ :; }
timeout(){ /bin/cat "$base/$i"; i=two; }
i=one''').replace('/proc/marble_usb','$base/one')
 def row(ep='81',id=225,kind='live',hit=200,q=133,hwo=1):
  return f'hw {kind} ep={ep} id={id} ns=60123456123 deq={q} ctrl=00000811 size=00000018 HWO={hwo} CHN=0 IOC=1 LST=0 gev=00000000 cached=0 pending=0 dsts=00000001 cmd=00000007 status=0 par=00000001/00000002/00000003 role=2 sw=2 irq=204 hits={hit}'
 tests=[
 ('h',row(),row(hit=204),['IN 2-live ep:81 q:133','d:4','prev H:1']),
 ('o',row('01'),row()+'\n'+row('01',hit=200),['OUT 2-live ep:01','d:0']),
 ('h',row(),row(kind='end'),['IN 2-end','No matched live pair','d:?']),
 ('h',row(),row(id=226),['id:226','No matched live pair','d:?']),
 ('h',row(),row(q=134),['q:134','d:?']),
 ('h',row(),row(hit=5),['hits:5 d:?']),
 ('h',row('01'),row('01'),['IN no tracked HW sample']),
 ('h',row(),row()[:-7],['IN 1-live','No matched live pair']),
 ('h','nothing',row(id=2**64-1,hit=4294967295)+'\n'+row(kind='end'),['IN 2-live','end id:225','d:?']),
 ('h',row(),row(hwo=0),['HWO:0 CHN:0 IOC:1 LST:0','prev H:1'])]
 for k,(mode,first,second,want) in enumerate(tests,1):
  put(t/'one',first);put(t/'two',second)
  run=sp.run(['/bin/sh','-s',mode],input=hw,text=True,capture_output=True,env={'base':str(t)},timeout=5)
  out=run.stdout
  assert run.returncode==0 and not run.stderr,(k,run.stderr)
  assert len(out.splitlines())<=12 and max(map(len,out.splitlines()))<=32,out
  assert all(s in out for s in want),(k,out,want)
  if k==1: print(out)
 print('PASS 10/10 hardware screen cases')
 put(t/'disk/sys/devices/dwc3/xhci-hcd.0.auto/marble_ports','00020e33 ffffffff')
 put(t/'disk/sys/class/power_supply/usb/voltage_now','4980000')
 put(t/'disk/proc/marble_ep0','1 EP0_SETUP 06/0100/0040')
 script=script.replace('/proc/marble_ep0','$base/proc/marble_ep0').replace('/proc/marble_host','$base/proc/marble_host').replace('1 dmesg','1 /bin/true')
 for mode,terms in [('p',['U2 00020e33 P1 C1 D1 E1 R1','PLS:1 SPD:3','U3 unavailable','p core done','p done']),('v',['4980000']),('e',['EP0_SETUP 06/0100/0040']),('w',['Last U2/U3 00020e33/ffffffff','00 hos/sou','25 dev/sin'])]:
  run=sp.run(['/bin/sh','-s',mode],input=script,text=True,capture_output=True,env={'base':str(t/'disk'),'other':str(t/'pc')},timeout=20)
  print(run.stdout)
  assert run.returncode==0 and not run.stderr and all(term in run.stdout for term in terms),(run.stderr,terms)
  assert max(map(len,run.stdout.splitlines()))<=32 and len(run.stdout.splitlines())<=18
 print('PASS 4/4 ports, setup and role edges')
 g=t/'mtp/config/usb_gadget/g1'
 put(g/'UDC','a600000.dwc3')
 put(g/'os_desc/use','1');put(g/'os_desc/qw_sign','MSFT100');put(g/'os_desc/b_vendor_code','0x1')
 put(g/'functions/ffs.mtp/ready','1')
 (g/'configs/b.1').mkdir(parents=True)
 for i,n in enumerate(('mtp','adb'),1):(g/'configs/b.1'/f'f{i}').symlink_to(g/'functions'/('ffs.'+n))
 put(t/'mtp/proc/111/comm','recovery')
 (t/'mtp/proc/111/fd').mkdir(parents=True)
 for i in range(4):
  put(t/'mtp/dev/usb-ffs/mtp'/f'ep{i}','')
  if i!=3:(t/'mtp/proc/111/fd'/str(i)).symlink_to('/dev/usb-ffs/mtp/ep'+str(i))
 mtp=script.replace('g=/config/','g=$base/config/').replace('in /proc/[','in $base/proc/[').replace('-e "/dev/usb-ffs/', '-e "$base/dev/usb-ffs/')
 mtp='getprop(){ echo "mtp,adb"; }\n'+mtp
 run=sp.run(['/bin/sh','-s','m'],input=mtp,text=True,capture_output=True,env={'base':str(t/'mtp')},timeout=8)
 print(run.stdout)
 assert run.returncode==0 and not run.stderr and all(s in run.stdout for s in ['MTP nodes:0123','MTP fd: 0 1 2\n','f1 ffs.mtp','f2 ffs.adb','MSFT100']),run.stderr
 print('PASS MTP present ep3 node, no observed ep3 fd')

 assert 'regulator' not in src and 'debugfs' not in src
 put(t/'disk/sys/devices/dwc3/xhci-hcd.0.auto/marble_ports','000006e1 0a0002b0')
 put(t/'disk/proc/marble_host','epoch=1 start=1 valid=1ff\nphy_flags=1\nrepeater=0\nphy=0\nlegacy=0\ncfg=00002400\nlast=000006e1 changes=5\nCSC=1 PR=1 PRC=0 PED=0\nresets=1\nresult=-110 first=-110')
 descriptor='GD 06/0100/0040 a18 s0 1201000200000040172748ff000101020301'
 put(t/'disk/proc/marble_ep0','pending\n'*18+descriptor+'\nGD 06/0200/0009 a9 s0')
 for mode,terms in [('p',['U2last:000006e1 #1 n:5','CSC:1 PR:1 PRC:0 PE:0','Reset:1 rc:-110 1st:-110','F:1/1 CFG:00002400','Rep:0 PHY:0 Leg:0','U2 000006e1 P1 C1 D0 E0 R0','PLS:7 SPD:1 OC:0 PRC:0','U3 0a0002b0 P1 C0 D0 E0 R1','EP0:GD 06/0100/0040 a18 s0']),('e',[descriptor,'GD 06/0200/0009 a9 s0'])]:
  x=sp.run(['/bin/sh','-s',mode],input=script,text=True,capture_output=True,env={'base':str(t/'disk')},timeout=5)
  print(x.stdout)
  assert not x.stderr and not x.returncode and all(i in x.stdout for i in terms),x
  if mode=='p':
   assert x.stdout.index('p core done')<x.stdout.index('host/source') and '4980000' not in x.stdout
   assert len(x.stdout.splitlines()) <= 16 and max(map(len,x.stdout.splitlines()))<=32
 print('PASS mock host history, V3.24 PORTSC, voltage isolation and EP0 summary')
