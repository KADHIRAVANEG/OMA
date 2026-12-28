/* Bounded native Target A stream controls. All Rights Reserved. */
#include "oma_protocol.h"
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

#define FRAME_BYTES 74u
#define PAYLOAD_BYTES 64u

/* Independent reference: division-free polynomial steps, explicit 7-bit
 * shift-register stages, little-endian sequence, big-endian CRC fields. */
static uint16_t crc(const uint8_t *bytes, size_t n) {
    uint16_t result = UINT16_C(0xffff);
    for (size_t i=0; i<n; i++) {
        for (unsigned bit=0; bit<8; bit++) {
            unsigned feedback = ((result>>15) ^ (bytes[i]>>(7-bit))) & 1u;
            result = (uint16_t)((uint32_t)result*2u);
            if (feedback) result ^= UINT16_C(0x1021);
        }
    }
    return result;
}
static void reference(uint32_t seq, uint8_t f[FRAME_BYTES]) {
    f[0]=0xaa; f[1]=0x55;
    for (unsigned i=0; i<4; i++) f[2+i]=(uint8_t)(seq>>(8*i));
    uint16_t c=crc(f,6);
    f[6]=(uint8_t)(c>>8); f[7]=(uint8_t)c;
    unsigned stage[7];
    unsigned seed=(unsigned)(seq%127u)+1u;
    for (unsigned i=0; i<7; i++) stage[i]=(seed>>(6-i))&1u;
    for (unsigned i=0; i<PAYLOAD_BYTES; i++) {
        unsigned value=0;
        for (unsigned j=0; j<8; j++) {
            value=value*2u+stage[0];
            unsigned next=stage[0]^stage[1];
            for (unsigned k=0; k<6; k++) stage[k]=stage[k+1];
            stage[6]=next;
        }
        f[8+i]=(uint8_t)value;
    }
    c=crc(f+8,PAYLOAD_BYTES);
    f[72]=(uint8_t)(c>>8); f[73]=(uint8_t)c;
}

/* An intact record must advance exactly once, and only on its last byte.
 * This is stronger than checking the final number of accepted candidates. */
static bool intact(struct oma_receiver *r, const uint8_t f[FRAME_BYTES], uint32_t seq) {
    uint32_t before=r->count.good_frames;
    for (size_t i=0; i<FRAME_BYTES; i++) {
        oma_receive(r,f[i]);
        if (i+1<FRAME_BYTES && r->count.good_frames!=before) return false;
    }
    return r->count.good_frames==before+1 && r->expected_sequence==seq+1u;
}

struct counts { unsigned tests, all_four, three, failures; };

static void group(uint32_t start, bool all_octets, struct counts *total) {
    uint8_t frames[4][FRAME_BYTES], produced[OMA_FRAME];
    for (unsigned i=0; i<4; i++) {
        reference(start+i,frames[i]);
        oma_frame(start+i,produced);
        if (OMA_FRAME!=FRAME_BYTES || memcmp(frames[i],produced,FRAME_BYTES)!=0) {
            fprintf(stderr,"reference frame differs for sequence %" PRIu32 "\n", start+i);
            total->failures++;
            return;
        }
    }
    const uint8_t sentinels[]={0,0xaa,0x55,0xff};
    unsigned nvalues=all_octets ? 256u : (unsigned)sizeof(sentinels);
    for (unsigned cut=0; cut<=FRAME_BYTES; cut++) {
        for (unsigned j=0; j<nvalues; j++) {
            uint8_t extra=all_octets ? (uint8_t)j : sentinels[j];
            struct oma_receiver r;
            oma_receiver_reset(&r);
            bool ok=intact(&r,frames[0],start);
            /* Insert exactly one octet within or adjacent to frame 1. */
            uint8_t inserted[FRAME_BYTES+1];
            memcpy(inserted,frames[1],cut);
            inserted[cut]=extra;
            memcpy(inserted+cut+1,frames[1]+cut,FRAME_BYTES-cut);
            bool intact_middle=memcmp(inserted,frames[1],FRAME_BYTES)==0
                || memcmp(inserted+1,frames[1],FRAME_BYTES)==0;
            for (unsigned i=0; i<sizeof(inserted); i++) oma_receive(&r,inserted[i]);
            uint32_t mid=r.count.good_frames;
            ok=ok && mid==(intact_middle ? 2u : 1u)
                && r.expected_sequence==start+mid;
            bool post=intact(&r,frames[2],start+2u);
            bool tail=intact(&r,frames[3],start+3u);
            ok=ok && post && tail && r.count.good_frames==mid+2u
                && r.expected_sequence==start+4u && r.count.reordered==0
                && r.count.sequence_gaps==2u-mid && r.used==0;
            total->tests++;
            if (!ok) {
                if (total->failures<10)
                    fprintf(stderr,"start=%" PRIu32 " cut=%u extra=%02x mid=%" PRIu32
                        " good=%" PRIu32 " gaps=%" PRIu32 "\n",
                        start,cut,(unsigned)extra,mid,r.count.good_frames,r.count.sequence_gaps);
                total->failures++;
            } else if (mid==2) total->all_four++;
            else total->three++;
        }
    }
}

int main(void) {
    struct counts sentinel={0}, boundary={0};
    for (uint32_t start=0; start<256; start++) group(start,false,&sentinel);
    /* Distinct high-byte sequence changes, half-range crossing and wrap. */
    const uint32_t starts[]={UINT32_C(0x0000fffe),UINT32_C(0x00fffffe),
        UINT32_C(0x7ffffffe),UINT32_C(0xfffffffe)};
    for (unsigned i=0; i<sizeof(starts)/sizeof(starts[0]); i++) group(starts[i],true,&boundary);
    printf("sentinel controls=%u four=%u three=%u failures=%u\n",sentinel.tests,
        sentinel.all_four,sentinel.three,sentinel.failures);
    printf("boundary controls=%u four=%u three=%u failures=%u\n",boundary.tests,
        boundary.all_four,boundary.three,boundary.failures);
    if (sentinel.tests!=76800u || boundary.tests!=76800u ||
        sentinel.failures || boundary.failures) return 1;
    return 0;
}
