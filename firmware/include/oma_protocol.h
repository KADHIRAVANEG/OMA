/* Copyright © 2026 Kadhiravan EG. All Rights Reserved. */
#ifndef OMA_PROTOCOL_H
#define OMA_PROTOCOL_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#define OMA_PAYLOAD 64u
#define OMA_FRAME 74u
struct oma_counters {
    uint32_t frames, good_frames, bad_headers, bad_crc, sequence_gaps, reordered;
    uint64_t evaluated_bits, bit_errors;
};
struct oma_receiver {
    uint8_t buffer[OMA_FRAME];
    uint8_t used;
    bool sequence_valid;
    uint32_t expected_sequence;
    struct oma_counters count;
};
uint16_t oma_crc16(const uint8_t *data, size_t length);
uint8_t oma_prbs_byte(uint8_t *state);
void oma_frame(uint32_t sequence, uint8_t output[OMA_FRAME]);
void oma_receiver_reset(struct oma_receiver *receiver);
bool oma_receive(struct oma_receiver *receiver, uint8_t byte);
#endif
