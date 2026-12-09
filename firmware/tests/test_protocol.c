#include "oma_protocol.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static void feed(struct oma_receiver *r,uint8_t *frame){for(size_t i=0;i<OMA_FRAME;i++)oma_receive(r,frame[i]);}
static void feed_sequence(struct oma_receiver *r,uint32_t sequence) {
    uint8_t frame[OMA_FRAME];oma_frame(sequence,frame);feed(r,frame);
}
static void check_stale_sequences(void) {
    struct oma_receiver r;oma_receiver_reset(&r);uint8_t f[OMA_FRAME];
    feed_sequence(&r,0);feed_sequence(&r,1);feed_sequence(&r,0);feed_sequence(&r,2);
    assert(r.expected_sequence==3 && r.count.sequence_gaps==0 && r.count.reordered==1);
    assert(r.count.frames==4 && r.count.good_frames==3 && r.count.evaluated_bits==2048);

    /* A late frame does not fill an observed gap, but its errors remain raw evidence. */
    oma_receiver_reset(&r);feed_sequence(&r,10);feed_sequence(&r,13);
    oma_frame(12,f);f[8]^=1;feed(&r,f);feed_sequence(&r,14);
    assert(r.expected_sequence==15 && r.count.sequence_gaps==2 && r.count.reordered==1);
    assert(r.count.frames==4 && r.count.good_frames==3 && r.count.evaluated_bits==2048);
    assert(r.count.bit_errors==1 && r.count.bad_crc==1);

    /* The modular comparison keeps the forward cursor even for a pre-wrap replay. */
    oma_receiver_reset(&r);feed_sequence(&r,UINT32_MAX-1u);feed_sequence(&r,UINT32_MAX);
    feed_sequence(&r,0);feed_sequence(&r,UINT32_MAX);feed_sequence(&r,1);
    assert(r.expected_sequence==2 && r.count.sequence_gaps==0 && r.count.reordered==1);
    assert(r.count.frames==5 && r.count.good_frames==4 && r.count.evaluated_bits==2560);

    /* Exactly half the sequence space is ambiguous and cannot advance the cursor. */
    oma_receiver_reset(&r);feed_sequence(&r,0);
    feed_sequence(&r,UINT32_C(0x80000001));feed_sequence(&r,1);
    assert(r.expected_sequence==2 && r.count.sequence_gaps==0 && r.count.reordered==1);
    assert(r.count.frames==3 && r.count.good_frames==2 && r.count.evaluated_bits==1536);
}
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
    check_stale_sequences();
    puts("PASS: CRC known vector, PRBS period, bit-error injection, framing recovery, sequence loss/wrap, stale frames, CRC-only error and 10000-frame stream");
}
