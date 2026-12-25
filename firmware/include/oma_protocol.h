/* Copyright © 2026 Kadhiravan EG. All Rights Reserved. */
#ifndef OMA_PROTOCOL_H
#define OMA_PROTOCOL_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#define OMA_PAYLOAD 64u
#define OMA_FRAME 74u
#define OMA_DIAGNOSTIC_CAPACITY 352u
struct oma_counters {
    /* Sequence gaps/reorder refer to payload-qualified candidates only.
     * Raw candidate/CRC/mismatch evidence is independent and can overlap. */
    uint32_t frames, good_frames, bad_headers, bad_crc, sequence_gaps, reordered;
    uint64_t evaluated_bits, bit_errors;
};
/* A portable TX queue gate. A software frame boundary is not wire idle. */
struct oma_tx_gate {
    uint8_t offset;
    bool pause_requested, pending_tail;
};
bool oma_tx_can_queue(const struct oma_tx_gate *gate);
bool oma_tx_note_queued(struct oma_tx_gate *gate);
void oma_tx_note_complete(struct oma_tx_gate *gate);
bool oma_tx_is_paused(const struct oma_tx_gate *gate);
/* Apply a clean console byte; return true only for a clean reset request.
 * Actual receive reset still requires the separate local drain gate. */
/* Append the ASCII CRC suffix and LF to a complete report prefix. */
bool oma_console_seal(char *buffer,size_t capacity,size_t length);
bool oma_console_command(struct oma_tx_gate *gate,uint8_t byte,bool uart_error,uint32_t *diagnostic_faults);
bool oma_rx_reset_allowed(const struct oma_tx_gate *gate,bool ring_empty,bool rx_pending);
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
