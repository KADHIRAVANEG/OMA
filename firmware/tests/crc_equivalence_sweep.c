/* Original OMA software control; Copyright © 2026 Kadhiravan EG. All Rights Reserved. */
#include "oma_protocol.h"
#include <assert.h>
#include <stdio.h>

static uint16_t reference_step(uint16_t crc,uint8_t byte){
    crc^=(uint16_t)byte<<8;
    for(unsigned b=0;b<8;b++){
        bool top=(crc&0x8000u)!=0;
        crc=(uint16_t)((uint32_t)crc*2u);
        if(top)crc^=0x1021u;
    }
    return crc;
}
int main(void){
    uint8_t seen[65536]={0},data[3];
    for(unsigned a=0;a<256;a++){
        data[0]=(uint8_t)a;
        for(unsigned b=0;b<256;b++){
            data[1]=(uint8_t)b;
            uint16_t state=reference_step(reference_step(0xffffu,data[0]),data[1]);
            assert(!seen[state]);seen[state]=1;
            assert(oma_crc16(data,2)==state);
            for(unsigned c=0;c<256;c++){
                data[2]=(uint8_t)c;
                assert(oma_crc16(data,3)==reference_step(state,data[2]));
            }
        }
    }
    for(unsigned i=0;i<65536;i++)assert(seen[i]);
    puts("PASS: all 65,536 reachable CRC states and all 16,777,216 state/byte transitions");
}
