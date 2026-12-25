/* Optional bounded host-only header-erasure controls. All Rights Reserved. */
#include "oma_protocol.h"
#include <inttypes.h>
#include <stdio.h>

static void feed(struct oma_receiver *r, uint32_t seq, int erased) {
    uint8_t frame[OMA_FRAME];
    oma_frame(seq, frame);
    for (size_t i=0; i<OMA_FRAME; i++) {
        if (erased < 0 || i != (size_t)erased) oma_receive(r, frame[i]);
    }
}
int main(void) {
    unsigned failures=0;
    for (uint32_t seq=0; seq<UINT32_C(65536); seq++) {
        for (int erase=0; erase<8; erase++) {
            struct oma_receiver r;
            oma_receiver_reset(&r);
            feed(&r, seq, -1);
            feed(&r, seq+1, erase);
            feed(&r, seq+2, -1);
            feed(&r, seq+3, -1);
            if (r.count.good_frames!=3 || r.expected_sequence!=seq+4) {
                if (failures<10) fprintf(stderr, "seq=%" PRIu32 " offset=%d good=%" PRIu32
                    " frames=%" PRIu32 " expected=%" PRIu32 "\n",
                    seq+1, erase, r.count.good_frames, r.count.frames, r.expected_sequence);
                failures++;
            }
        }
    }
    printf("524288 bounded header-erasure controls; failures=%u\n", failures);
    return failures ? 1 : 0;
}
