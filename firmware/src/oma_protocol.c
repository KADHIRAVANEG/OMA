/* Original test protocol; Copyright © 2026 Kadhiravan EG. All Rights Reserved. */
#include "oma_protocol.h"
#include <string.h>
/* Eight zero-bit polynomial steps for each high byte, generated from
 * x^16+x^12+x^5+1. Keep the table in flash on AVR, not in SRAM. */
#ifdef __AVR__
#include <avr/pgmspace.h>
#define OMA_CRC_STORAGE PROGMEM
#define OMA_CRC_ENTRY(i) pgm_read_word(&crc_bytes[i])
#else
#define OMA_CRC_STORAGE
#define OMA_CRC_ENTRY(i) crc_bytes[i]
#endif
static const uint16_t crc_bytes[256] OMA_CRC_STORAGE={
    0x0000u, 0x1021u, 0x2042u, 0x3063u, 0x4084u, 0x50a5u, 0x60c6u, 0x70e7u,
    0x8108u, 0x9129u, 0xa14au, 0xb16bu, 0xc18cu, 0xd1adu, 0xe1ceu, 0xf1efu,
    0x1231u, 0x0210u, 0x3273u, 0x2252u, 0x52b5u, 0x4294u, 0x72f7u, 0x62d6u,
    0x9339u, 0x8318u, 0xb37bu, 0xa35au, 0xd3bdu, 0xc39cu, 0xf3ffu, 0xe3deu,
    0x2462u, 0x3443u, 0x0420u, 0x1401u, 0x64e6u, 0x74c7u, 0x44a4u, 0x5485u,
    0xa56au, 0xb54bu, 0x8528u, 0x9509u, 0xe5eeu, 0xf5cfu, 0xc5acu, 0xd58du,
    0x3653u, 0x2672u, 0x1611u, 0x0630u, 0x76d7u, 0x66f6u, 0x5695u, 0x46b4u,
    0xb75bu, 0xa77au, 0x9719u, 0x8738u, 0xf7dfu, 0xe7feu, 0xd79du, 0xc7bcu,
    0x48c4u, 0x58e5u, 0x6886u, 0x78a7u, 0x0840u, 0x1861u, 0x2802u, 0x3823u,
    0xc9ccu, 0xd9edu, 0xe98eu, 0xf9afu, 0x8948u, 0x9969u, 0xa90au, 0xb92bu,
    0x5af5u, 0x4ad4u, 0x7ab7u, 0x6a96u, 0x1a71u, 0x0a50u, 0x3a33u, 0x2a12u,
    0xdbfdu, 0xcbdcu, 0xfbbfu, 0xeb9eu, 0x9b79u, 0x8b58u, 0xbb3bu, 0xab1au,
    0x6ca6u, 0x7c87u, 0x4ce4u, 0x5cc5u, 0x2c22u, 0x3c03u, 0x0c60u, 0x1c41u,
    0xedaeu, 0xfd8fu, 0xcdecu, 0xddcdu, 0xad2au, 0xbd0bu, 0x8d68u, 0x9d49u,
    0x7e97u, 0x6eb6u, 0x5ed5u, 0x4ef4u, 0x3e13u, 0x2e32u, 0x1e51u, 0x0e70u,
    0xff9fu, 0xefbeu, 0xdfddu, 0xcffcu, 0xbf1bu, 0xaf3au, 0x9f59u, 0x8f78u,
    0x9188u, 0x81a9u, 0xb1cau, 0xa1ebu, 0xd10cu, 0xc12du, 0xf14eu, 0xe16fu,
    0x1080u, 0x00a1u, 0x30c2u, 0x20e3u, 0x5004u, 0x4025u, 0x7046u, 0x6067u,
    0x83b9u, 0x9398u, 0xa3fbu, 0xb3dau, 0xc33du, 0xd31cu, 0xe37fu, 0xf35eu,
    0x02b1u, 0x1290u, 0x22f3u, 0x32d2u, 0x4235u, 0x5214u, 0x6277u, 0x7256u,
    0xb5eau, 0xa5cbu, 0x95a8u, 0x8589u, 0xf56eu, 0xe54fu, 0xd52cu, 0xc50du,
    0x34e2u, 0x24c3u, 0x14a0u, 0x0481u, 0x7466u, 0x6447u, 0x5424u, 0x4405u,
    0xa7dbu, 0xb7fau, 0x8799u, 0x97b8u, 0xe75fu, 0xf77eu, 0xc71du, 0xd73cu,
    0x26d3u, 0x36f2u, 0x0691u, 0x16b0u, 0x6657u, 0x7676u, 0x4615u, 0x5634u,
    0xd94cu, 0xc96du, 0xf90eu, 0xe92fu, 0x99c8u, 0x89e9u, 0xb98au, 0xa9abu,
    0x5844u, 0x4865u, 0x7806u, 0x6827u, 0x18c0u, 0x08e1u, 0x3882u, 0x28a3u,
    0xcb7du, 0xdb5cu, 0xeb3fu, 0xfb1eu, 0x8bf9u, 0x9bd8u, 0xabbbu, 0xbb9au,
    0x4a75u, 0x5a54u, 0x6a37u, 0x7a16u, 0x0af1u, 0x1ad0u, 0x2ab3u, 0x3a92u,
    0xfd2eu, 0xed0fu, 0xdd6cu, 0xcd4du, 0xbdaau, 0xad8bu, 0x9de8u, 0x8dc9u,
    0x7c26u, 0x6c07u, 0x5c64u, 0x4c45u, 0x3ca2u, 0x2c83u, 0x1ce0u, 0x0cc1u,
    0xef1fu, 0xff3eu, 0xcf5du, 0xdf7cu, 0xaf9bu, 0xbfbau, 0x8fd9u, 0x9ff8u,
    0x6e17u, 0x7e36u, 0x4e55u, 0x5e74u, 0x2e93u, 0x3eb2u, 0x0ed1u, 0x1ef0u
};
uint16_t oma_crc16(const uint8_t *data, size_t length) {
    uint16_t crc=0xffffu;
    for(size_t i=0;i<length;i++){
        uint8_t index=(uint8_t)((crc>>8)^data[i]);
        crc=(uint16_t)((crc<<8)^OMA_CRC_ENTRY(index));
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
