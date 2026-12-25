/* Original test protocol; Copyright © 2026 Kadhiravan EG. All Rights Reserved. */
#include "oma_protocol.h"
#include <string.h>
uint16_t oma_crc16(const uint8_t *data, size_t length) {
    uint16_t crc=0xffffu;
    for(size_t i=0;i<length;i++) {
        crc^=(uint16_t)data[i]<<8;
        for(uint8_t b=0;b<8;b++) crc=(crc&0x8000u)?(uint16_t)((crc<<1)^0x1021u):(uint16_t)(crc<<1);
    }
    return crc;
}
uint8_t oma_prbs_byte(uint8_t *state) {
    uint8_t result=0;
    for(uint8_t bit=0;bit<8;bit++) {
        result=(uint8_t)((result<<1)|(*state>>6));
        *state=(uint8_t)(((*state<<1)|(((*state>>6)^(*state>>5))&1u))&0x7fu);
    }
    return result;
}
void oma_frame(uint32_t sequence,uint8_t output[OMA_FRAME]) {
    output[0]=0xaa;output[1]=0x55;
    for(uint8_t i=0;i<4;i++)output[2+i]=(uint8_t)(sequence>>(8*i));
    uint16_t crc=oma_crc16(output,6);output[6]=(uint8_t)(crc>>8);output[7]=(uint8_t)crc;
    uint8_t state=(uint8_t)((sequence%127u)+1u);
    for(uint8_t i=0;i<OMA_PAYLOAD;i++)output[8+i]=oma_prbs_byte(&state);
    crc=oma_crc16(output+8,OMA_PAYLOAD);output[72]=(uint8_t)(crc>>8);output[73]=(uint8_t)crc;
}
void oma_receiver_reset(struct oma_receiver *receiver) { memset(receiver,0,sizeof(*receiver)); }
/* A bad candidate can consume the start of the following frame when bytes
 * disappear. Keep its earliest plausible suffix, not its discarded prefix.
 * A complete embedded header must have a valid CRC. Incomplete headers are
 * rechecked by oma_receive as bytes arrive. Neither is proof of alignment. */
static void retain_header_suffix(struct oma_receiver *r,uint8_t consumed) {
    r->used=0;
    for(uint8_t i=1;i<consumed;i++) {
        uint8_t remaining=(uint8_t)(consumed-i);
        uint8_t *candidate=r->buffer+i;
        if(candidate[0]!=0xaa || (remaining>=2 && candidate[1]!=0x55))continue;
        if(remaining>=8) {
            uint16_t expected=((uint16_t)candidate[6]<<8)|candidate[7];
            if(oma_crc16(candidate,6)!=expected)continue;
        }
        memmove(r->buffer,candidate,remaining);r->used=remaining;return;
    }
}
bool oma_receive(struct oma_receiver *r,uint8_t byte) {
    if(r->used==0 && byte!=0xaa)return false;
    if(r->used==1 && byte!=0x55){r->used=(byte==0xaa)?1:0;return false;}
    r->buffer[r->used++]=byte;
    if(r->used==8) {
        uint16_t expected=((uint16_t)r->buffer[6]<<8)|r->buffer[7];
        if(oma_crc16(r->buffer,6)!=expected){r->count.bad_headers++;retain_header_suffix(r,8);return false;}
    }
    if(r->used<OMA_FRAME)return false;
    r->used=0;
    uint32_t seq=0;
    for(uint8_t i=0;i<4;i++)seq|=(uint32_t)r->buffer[2+i]<<(8*i);
    uint8_t state=(uint8_t)((seq%127u)+1u);uint16_t errors=0;
    for(uint8_t i=0;i<OMA_PAYLOAD;i++) {
        uint8_t difference=oma_prbs_byte(&state)^r->buffer[8+i];
        while(difference){errors+=(difference&1u);difference>>=1;}
    }
    uint16_t received=((uint16_t)r->buffer[72]<<8)|r->buffer[73];
    bool crc_good=oma_crc16(r->buffer+8,OMA_PAYLOAD)==received;
    r->count.frames++;r->count.evaluated_bits+=(uint64_t)OMA_PAYLOAD*8;r->count.bit_errors+=errors;
    if(!crc_good)r->count.bad_crc++;
    if(!crc_good || errors!=0){
        /* A shifted header can collide with its CRC. Do not allow a
         * damaged candidate to move the delivery cursor or poison
         * following intact frames. Raw mismatch evidence is retained. */
        retain_header_suffix(r,OMA_FRAME);
        return true;
    }
    /* Sequence evidence is evaluated only for payload-qualified frames. */
    uint32_t delta=seq-r->expected_sequence;
    bool in_order_or_ahead=!r->sequence_valid || delta<UINT32_C(0x80000000);
    if(in_order_or_ahead) {
        if(r->sequence_valid)r->count.sequence_gaps+=delta;
        r->sequence_valid=true;r->expected_sequence=seq+1;
        r->count.good_frames++;
    } else {
        r->count.reordered++;
    }
    return true;
}

bool oma_tx_can_queue(const struct oma_tx_gate *gate) {
    return !gate->pause_requested || gate->offset!=0;
}
bool oma_tx_note_queued(struct oma_tx_gate *gate) {
    /* Called once after a byte was actually queued and TXC cleared. */
    gate->pending_tail=true;
    if(++gate->offset==OMA_FRAME){gate->offset=0;return true;}
    return false;
}
void oma_tx_note_complete(struct oma_tx_gate *gate) {
    /* Caller must observe a fresh hardware TXC, not merely UDRE. */
    gate->pending_tail=false;
}
bool oma_tx_is_paused(const struct oma_tx_gate *gate) {
    return gate->pause_requested && gate->offset==0 && !gate->pending_tail;
}
bool oma_console_seal(char *buffer,size_t capacity,size_t length) {
    static const char hex[]="0123456789abcdef";
    static const char suffix[]=" linecrc=";
    if(length>=capacity || capacity-length<15u)return false;
    uint16_t crc=oma_crc16((const uint8_t*)buffer,length);
    memcpy(buffer+length,suffix,sizeof(suffix)-1u);
    length+=sizeof(suffix)-1u;
    for(uint8_t i=0;i<4;i++)buffer[length++]=hex[(crc>>(12u-4u*i))&15u];
    buffer[length++]='\n';buffer[length]='\0';
    return true;
}
bool oma_console_command(struct oma_tx_gate *gate,uint8_t byte,bool uart_error,uint32_t *diagnostic_faults) {
    if(uart_error){(*diagnostic_faults)++;return false;}
    if(byte=='p')gate->pause_requested=true;
    if(byte=='s')gate->pause_requested=false;
    return byte=='r';
}
bool oma_rx_reset_allowed(const struct oma_tx_gate *gate,bool ring_empty,bool rx_pending) {
    return oma_tx_is_paused(gate) && ring_empty && !rx_pending;
}
