#include "oma_protocol.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static void feed(struct oma_receiver *r,uint8_t *frame){for(size_t i=0;i<OMA_FRAME;i++)oma_receive(r,frame[i]);}
static void check_recovery_after_erased_byte(void) {
    struct oma_receiver r;oma_receiver_reset(&r);uint8_t f[OMA_FRAME];
    oma_frame(0,f);feed(&r,f);
    oma_frame(1,f);
    /* A UART error or ring overrun can remove a byte without marking its position. */
    for(size_t i=0;i<OMA_FRAME;i++)if(i!=15u)oma_receive(&r,f[i]);
    oma_frame(2,f);feed(&r,f);oma_frame(3,f);feed(&r,f);
    assert(r.count.good_frames==3 && r.count.frames==4);
    assert(r.count.bad_crc==1 && r.count.sequence_gaps==1 && r.expected_sequence==4);
    assert(r.count.bit_errors>0); /* Byte erasure is not a physical bit flip. */

    /* Across the whole PRBS seed cycle, recover after losing one or several
     * contiguous payload bytes. Exercise a retained sync, partial header and
     * a full CRC-checked next header without any new wire format. */
    const size_t erased[]={1,2,7,8,16};
    for(uint32_t seq=0;seq<127;seq++) {
        for(size_t k=0;k<sizeof(erased)/sizeof(erased[0]);k++) {
            oma_receiver_reset(&r);
            oma_frame(seq,f);feed(&r,f);
            oma_frame(seq+1,f);
            for(size_t i=0;i<OMA_FRAME;i++)
                if(i<15 || i>=15+erased[k])oma_receive(&r,f[i]);
            oma_frame(seq+2,f);feed(&r,f);oma_frame(seq+3,f);feed(&r,f);
            assert(r.count.good_frames==3 && r.count.frames==4);
            assert(r.count.bad_crc==1 && r.count.sequence_gaps==1);
            assert(r.expected_sequence==seq+4);
        }
    }

    for(uint32_t seq=0;seq<127;seq++) {
        for(size_t erased_at=8;erased_at<OMA_FRAME;erased_at++) {
            oma_receiver_reset(&r);
            oma_frame(seq,f);feed(&r,f);
            oma_frame(seq+1,f);
            for(size_t i=0;i<OMA_FRAME;i++)if(i!=erased_at)oma_receive(&r,f[i]);
            oma_frame(seq+2,f);feed(&r,f);oma_frame(seq+3,f);feed(&r,f);
            if(r.count.good_frames!=3 || r.count.frames!=4) {
                fprintf(stderr,"erasure seq=%lu offset=%zu good=%lu frames=%lu\n",
                    (unsigned long)(seq+1),erased_at,(unsigned long)r.count.good_frames,
                    (unsigned long)r.count.frames);
                assert(false);
            }
        }
    }
    /* Concrete CRC collision: one erased byte can leave the CRC accepted,
     * even though the deterministic payload comparison detects corruption. */
    oma_receiver_reset(&r);oma_frame(124,f);feed(&r,f);
    oma_frame(125,f);
    for(size_t i=0;i<OMA_FRAME;i++)if(i!=30u)oma_receive(&r,f[i]);
    oma_frame(126,f);feed(&r,f);oma_frame(127,f);feed(&r,f);
    assert(r.count.good_frames==3 && r.count.frames==4);
    assert(r.count.bad_crc==0 && r.count.bit_errors==168 && r.count.sequence_gaps==1);

    /* A truncated false header containing the start of the actual header. */
    oma_receiver_reset(&r);
    oma_receive(&r,0xaa);oma_receive(&r,0x55);oma_receive(&r,0x42);
    oma_frame(9,f);feed(&r,f);
    assert(r.count.bad_headers==1 && r.count.good_frames==1);
    assert(r.expected_sequence==10);
}
static void feed_sequence(struct oma_receiver *r,uint32_t sequence) {
    uint8_t frame[OMA_FRAME];oma_frame(sequence,frame);feed(r,frame);
}
static void check_header_erasure_collision(void) {
    /* These three erased-header CRC collisions advanced the old cursor
     * 1.7 or 2.0 billion sequences and discarded later valid deliveries. */
    const uint32_t sequences[]={26150u,32246u,32246u};
    const size_t offsets[]={3u,4u,5u};
    struct oma_receiver r;uint8_t f[OMA_FRAME];
    for(size_t k=0;k<sizeof(offsets)/sizeof(offsets[0]);k++){
        uint32_t seq=sequences[k];
        oma_receiver_reset(&r);feed_sequence(&r,seq-1u);
        oma_frame(seq,f);
        for(size_t i=0;i<OMA_FRAME;i++)if(i!=offsets[k])oma_receive(&r,f[i]);
        feed_sequence(&r,seq+1u);feed_sequence(&r,seq+2u);
        assert(r.count.good_frames==3 && r.count.frames==4);
        assert(r.count.bad_headers==0 && r.count.bad_crc==1);
        assert(r.count.bit_errors>0 && r.count.sequence_gaps==1 && r.count.reordered==0);
        assert(r.expected_sequence==seq+3u);
    }
    /* A damaged first candidate may not establish an initial cursor. */
    oma_receiver_reset(&r);oma_frame(1000,f);f[8]^=1u;feed(&r,f);
    assert(!r.sequence_valid && r.count.frames==1 && r.count.bad_crc==1);
    feed_sequence(&r,3);
    assert(r.sequence_valid && r.expected_sequence==4 && r.count.good_frames==1);
    assert(r.count.sequence_gaps==0 && r.count.reordered==0);
}
static void check_stale_sequences(void) {
    struct oma_receiver r;oma_receiver_reset(&r);uint8_t f[OMA_FRAME];
    feed_sequence(&r,0);feed_sequence(&r,1);feed_sequence(&r,0);feed_sequence(&r,2);
    assert(r.expected_sequence==3 && r.count.sequence_gaps==0 && r.count.reordered==1);
    assert(r.count.frames==4 && r.count.good_frames==3 && r.count.evaluated_bits==2048);

    /* A damaged late candidate does not fill a gap or qualify for sequence
     * evidence; its mismatch and CRC evidence remain raw counters. */
    oma_receiver_reset(&r);feed_sequence(&r,10);feed_sequence(&r,13);
    oma_frame(12,f);f[8]^=1;feed(&r,f);feed_sequence(&r,14);
    assert(r.expected_sequence==15 && r.count.sequence_gaps==2 && r.count.reordered==0);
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
static void check_tx_gate(void) {
    struct oma_tx_gate gate={0};
    assert(oma_tx_can_queue(&gate) && !oma_tx_is_paused(&gate));
    assert(!oma_rx_reset_allowed(&gate,true,false));
    gate.pause_requested=true;
    assert(!oma_tx_can_queue(&gate) && oma_tx_is_paused(&gate));
    assert(oma_rx_reset_allowed(&gate,true,false));
    assert(!oma_rx_reset_allowed(&gate,false,false));
    assert(!oma_rx_reset_allowed(&gate,true,true));
    gate.pause_requested=false;
    assert(oma_tx_can_queue(&gate));
    /* A pause after any prefix must finish exactly the current frame. */
    for(unsigned prefix=1;prefix<=OMA_FRAME;prefix++) {
        memset(&gate,0,sizeof(gate));
        for(unsigned i=0;i<prefix;i++) {
            assert(oma_tx_can_queue(&gate));
            assert(oma_tx_note_queued(&gate)==(i+1==OMA_FRAME));
        }
        gate.pause_requested=true;
        assert(!oma_tx_is_paused(&gate));
        if(prefix<OMA_FRAME) {
            /* Temporary wire drain at a non-boundary cannot acknowledge. */
            oma_tx_note_complete(&gate);
            assert(!oma_tx_is_paused(&gate));
        }
        for(unsigned i=prefix;i<OMA_FRAME;i++) {
            assert(oma_tx_can_queue(&gate));
            assert(oma_tx_note_queued(&gate)==(i+1==OMA_FRAME));
        }
        assert(gate.offset==0 && !oma_tx_can_queue(&gate) && !oma_tx_is_paused(&gate));
        assert(!oma_rx_reset_allowed(&gate,true,false));
        oma_tx_note_complete(&gate);
        assert(oma_tx_is_paused(&gate));
        assert(oma_rx_reset_allowed(&gate,true,false));
        gate.pause_requested=false;
        assert(oma_tx_can_queue(&gate) && !oma_tx_is_paused(&gate));
    }
}
static void check_console_error_gate(void) {
    /* Every possible command byte with a witnessed UART error must leave
     * the existing TX state unchanged, refuse a reset and retain a fault. */
    for(unsigned paused=0;paused<2;paused++){
        for(unsigned byte=0;byte<256;byte++){
            struct oma_tx_gate gate={.offset=37,.pause_requested=paused!=0,.pending_tail=true};
            uint32_t faults=19;
            assert(!oma_console_command(&gate,(uint8_t)byte,true,&faults));
            assert(gate.offset==37 && gate.pause_requested==(paused!=0) && gate.pending_tail);
            assert(faults==20);
        }
    }
    struct oma_tx_gate gate={0};uint32_t faults=0;
    assert(!oma_console_command(&gate,'p',false,&faults) && oma_tx_is_paused(&gate));
    assert(oma_console_command(&gate,'r',false,&faults) && oma_rx_reset_allowed(&gate,true,false));
    assert(!oma_console_command(&gate,'s',true,&faults) && oma_tx_is_paused(&gate));
    assert(!oma_console_command(&gate,'r',true,&faults) && oma_tx_is_paused(&gate));
    assert(!oma_console_command(&gate,'s',false,&faults) && !oma_tx_is_paused(&gate));
    assert(oma_console_command(&gate,'r',false,&faults) && !oma_rx_reset_allowed(&gate,true,false));
    assert(!oma_console_command(&gate,'\n',false,&faults) && !oma_tx_is_paused(&gate));
    assert(faults==2);
}
static void check_console_seal(void) {
    char b[OMA_DIAGNOSTIC_CAPACITY]="123456789";
    assert(oma_console_seal(b,sizeof(b),9u));
    assert(strcmp(b,"123456789 linecrc=29b1\n")==0);
    char small[24]="123456789";
    assert(!oma_console_seal(small,23u,9u));
    assert(strcmp(small,"123456789")==0);
    assert(oma_console_seal(small,sizeof(small),9u));
    assert(strcmp(small,b)==0);
    assert(!oma_console_seal(small,sizeof(small),sizeof(small)));
    /* Largest possible prefix for this fixed report schema. */
    const char max_report[]="ms=4294967295 frames=4294967295 good=4294967295 bits=4294967295:4294967295 "
        "errors=4294967295:4294967295 gaps=4294967295 reorder=4294967295 crc=4294967295 "
        "hdr=4294967295 uart=4294967295 overrun=4294967295 up=1 epoch=4294967295 paused=1 "
        "txseq=4294967295 rxq=255 rxpending=1 resetrefused=4294967295 diagfault=4294967295 report=4294967295";
    assert(sizeof(max_report)==335u);
    memcpy(b,max_report,sizeof(max_report));
    assert(oma_console_seal(b,sizeof(b),sizeof(max_report)-1u));
    assert(strlen(b)==348u && strcmp(b+334," linecrc=261a\n")==0);
}
static void check_crc_byte_controls(void) {
    uint8_t data[2];
    /* Independent bit-at-a-time oracle, every two-byte input. */
    for(unsigned a=0;a<256;a++)for(unsigned b=0;b<256;b++){
        data[0]=(uint8_t)a;data[1]=(uint8_t)b;
        uint16_t ref=0xffffu;
        for(unsigned i=0;i<2;i++){
            ref^=(uint16_t)data[i]<<8;
            for(unsigned j=0;j<8;j++){
                bool high=(ref&0x8000u)!=0;
                ref=(uint16_t)((uint32_t)ref*2u);
                if(high)ref^=0x1021u;
            }
        }
        assert(oma_crc16(data,2)==ref);
    }
    assert(oma_crc16(data,0)==0xffffu);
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
    oma_frame(3,f);feed(&r,f);assert(r.count.sequence_gaps==2);
    oma_frame(4,f);f[3]^=1;feed(&r,f);assert(r.count.bad_headers>=1);
    oma_frame(5,f);feed(&r,f);assert(r.count.frames==4 && r.count.sequence_gaps==3);
    oma_receiver_reset(&r);oma_frame(0xffffffffUL,f);feed(&r,f);oma_frame(0,f);feed(&r,f);assert(r.count.sequence_gaps==0);
    oma_receiver_reset(&r);oma_frame(7,f);f[73]^=1;feed(&r,f);assert(r.count.bad_crc==1 && r.count.bit_errors==0 && r.count.good_frames==0);
    oma_receiver_reset(&r);for(unsigned n=0;n<10000;n++){oma_frame(n,f);feed(&r,f);}assert(r.count.good_frames==10000 && r.count.bit_errors==0);
    check_recovery_after_erased_byte();
    check_header_erasure_collision();
    check_stale_sequences();
    check_tx_gate();
    check_console_error_gate();
    check_console_seal();
    check_crc_byte_controls();
    puts("PASS: CRC known vector, PRBS period, bit-error injection, framing recovery, sequence loss/wrap, CRC-only error, byte-erasure recovery, header-erasure CRC collisions, stale sequences, TX tail gate, console error gate, report CRC, all 65536 two-byte CRC controls and 10000-frame stream");
}
