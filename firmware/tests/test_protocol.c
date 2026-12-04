#include "oma_protocol.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static void feed(struct oma_receiver *r,uint8_t *frame){for(size_t i=0;i<OMA_FRAME;i++)oma_receive(r,frame[i]);}
int main(void) {
    assert(oma_crc16((const uint8_t*)"123456789",9)==0x29b1);
    uint8_t state=1,seen[128]={0};
    for(unsigned i=0;i<127;i++){assert(state && !seen[state]);seen[state]=1;state=(uint8_t)(((state<<1)|(((state>>6)^(state>>5))&1))&127);}
    assert(state==1);
    struct oma_receiver r;oma_receiver_reset(&r);uint8_t f[OMA_FRAME];
    oma_frame(0,f);assert(f[0]==0xaa && f[1]==0x55 && f[2]==0);
    feed(&r,f);assert(r.count.good_frames==1 && r.count.evaluated_bits==512);
    oma_frame(1,f);f[12]^=5;feed(&r,f);assert(r.count.bit_errors==2 && r.count.bad_crc==1);
    oma_frame(3,f);feed(&r,f);assert(r.count.sequence_gaps==1);
    oma_frame(4,f);f[3]^=1;feed(&r,f);assert(r.count.bad_headers>=1);
    oma_frame(5,f);feed(&r,f);assert(r.count.frames==4 && r.count.sequence_gaps==2);
    oma_receiver_reset(&r);oma_frame(0xffffffffUL,f);feed(&r,f);oma_frame(0,f);feed(&r,f);assert(r.count.sequence_gaps==0);
    oma_receiver_reset(&r);oma_frame(7,f);f[73]^=1;feed(&r,f);assert(r.count.bad_crc==1 && r.count.bit_errors==0 && r.count.good_frames==0);
    oma_receiver_reset(&r);for(unsigned n=0;n<10000;n++){oma_frame(n,f);feed(&r,f);}assert(r.count.good_frames==10000 && r.count.bit_errors==0);
    puts("PASS: CRC known vector, PRBS period, bit-error injection, framing recovery, sequence loss/wrap, CRC-only error and 10000-frame stream");
}
