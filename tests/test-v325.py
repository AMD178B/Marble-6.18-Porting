"""Extract V3.25 functions verbatim; inject controller snapshots and completions."""
from pathlib import Path
import subprocess as sp, os
c=Path(os.environ['C'])
x=Path(os.environ['X'])
f=(c/'drivers/usb/dwc3/marble-io.c').read_text()
h=(c/'include/linux/usb/marble_io.h').read_text()
src=r'''
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <assert.h>
#include <pthread.h>
#include <errno.h>
#define BIT(i) (1u << (i))
#define DEFINE_RAW_SPINLOCK(l) pthread_mutex_t l=PTHREAD_MUTEX_INITIALIZER
#define raw_spin_lock_irqsave(l,f) do{(f)=0;pthread_mutex_lock(l);}while(0)
#define raw_spin_unlock_irqrestore(l,f) do{(void)(f);pthread_mutex_unlock(l);}while(0)
#define READ_ONCE(x) (x)
#define USB_DT_DEVICE_SIZE 18
#define USB_DT_DEVICE 1
#define USB_DIR_IN 128
#define USB_REQ_GET_DESCRIPTOR 6
#define le16_to_cpu(x) (x)
#define U32_MAX UINT32_MAX
#define EXPORT_SYMBOL_GPL(x)
#define min_t(t,a,b) ((t)(a)<(t)(b)?(a):(b))
typedef uint32_t u32;
typedef uint16_t u16;
typedef uint8_t u8;
static bool mi_enabled=true;
struct dwc3 { int id; };
struct usb_ctrlrequest { u8 bRequestType,bRequest;u16 wValue,wLength; };
struct usb_request { int status; u32 actual,length; void *buf,*sg; bool dma_mapped; };
''' + h[h.index('enum marble_host_step'):h.index('enum marble_io_stage')] + f[f.index('struct mi_descriptor {'):f.index('static void mi_desc_show(struct seq_file *m)\n{')] + f[f.index('struct mi_host {'):f.index('static int mi_host_show')] + r'''
int main(void) {
 struct dwc3 a={0},b={1};
 struct usb_ctrlrequest d={128,6,256,64};
 unsigned count=0;
 for (int n=0;n<=64;n++)for(int z=0;z<8;z++) {
   unsigned char *buf=malloc(n?n:1);memset(buf,0x12,n);
   struct usb_request r={0,n,n,buf,NULL,false};
   if(z==1)r.status=-EPIPE;
   if(z==2)r.actual=n+1;
   if(z==3)r.sg=buf;
   if(z==4)r.dma_mapped=true;
   if(z==5)r.buf=NULL;
   if(z==6)r.actual=UINT32_MAX;
   d.wLength=z==7?8:64;
   marble_desc_setup(&a,&d);
   marble_desc_done(&b,&r);assert(mi_desc[0].status==-EINPROGRESS);
   marble_desc_done(&a,&r);assert(mi_desc[0].status==r.status && mi_desc[0].actual==r.actual);
   int copied=(!z || (z==7 && n<=8))?(n>18?18:n):0;
   assert(mi_desc[0].count==copied);
   for(int i=0;i<18;i++)assert(mi_desc[0].data[i]==(i<copied?0x12:0));
   struct mi_descriptor prior=mi_desc[0];
   d.wValue=0x301;marble_desc_setup(&a,&d);marble_desc_done(&a,&r);
   assert(!mi_desc[1].count && !memcmp(&prior,&mi_desc[0],sizeof(prior)));
   d.wValue=256;marble_desc_setup(&a,&d);d.bRequestType=0xc0;marble_desc_setup(&a,&d);
   marble_desc_done(&a,&r);assert(mi_pending==-1 && mi_desc[0].status==-EINPROGRESS);
   d.bRequestType=128;free(buf);count++;
 }
 printf("PASS descriptor boundaries, type, null, DMA, SG, stale setup, owner, lengths: %u\n",count);
 marble_host_event(MH_START,1);
 marble_host_event(MH_PORT,0x6e1);
 assert(mi_host.last==0x6e1 && mi_host.changes==1 && !(mi_host.seen&0x220012));
 marble_host_event(MH_PORT,0x6e1);marble_host_event(MH_PORT,U32_MAX);
 assert(mi_host.changes==1);
 marble_host_event(MH_PORT,BIT(17));marble_host_event(MH_RESET,0);
 marble_host_event(MH_PORT,BIT(4));marble_host_event(MH_RESULT,-ETIMEDOUT);
 marble_host_event(MH_PORT,BIT(21)|2);marble_host_event(MH_RESULT,0);
 marble_host_event(MH_PORT,0x6e1);marble_host_event(MH_PHY,-EIO);
 assert((mi_host.seen&0x220012)==0x220012 && mi_host.first==-ETIMEDOUT);
 assert(mi_host.phy==-EIO && mi_host.result==0 && mi_host.resets==1);
 marble_host_event(MH_START,1);assert(mi_host.epoch==2 && !mi_host.first && !mi_host.seen && mi_host.valid==1);
 puts("PASS U2 000006e1, sticky CSC PR PRC PED, reset, first errno, all ones, generation");
}
'''
p=x/'controller25.c';p.write_text(src)
for cc,options,env in [('clang',['-fsanitize=address,undefined','-fno-sanitize-recover=all'],[]),('aarch64-linux-gnu-gcc',['-static'],['qemu-aarch64'])]:
 out=x/('controller25.'+cc)
 sp.run([cc,'-O1','-Wall','-Werror','-pthread',*options,p,'-o',out],check=True)
 sp.run([*env,out],check=True)
