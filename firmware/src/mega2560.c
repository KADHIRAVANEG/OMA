/* A000067 purchased endpoint only. Copyright © 2026 Kadhiravan EG. All Rights Reserved.
 * No hardware operation is claimed by successful compilation.
 */
#ifndef F_CPU
#define F_CPU 16000000UL
#endif
#include <avr/io.h>
#include <avr/interrupt.h>
#include <util/atomic.h>
#include <stdio.h>
#include <string.h>
#include "oma_protocol.h"
static volatile uint32_t milliseconds,uart_errors,ring_overruns;
static volatile uint8_t head,tail,ring[256];
ISR(TIMER0_COMPA_vect){milliseconds++;}
ISR(USART1_RX_vect){
    uint8_t status=UCSR1A,byte=UDR1;
    if(status&(_BV(FE1)|_BV(DOR1)|_BV(UPE1))){uart_errors++;return;}
    uint8_t next=(uint8_t)(head+1);
    if(next==tail){ring_overruns++;return;}ring[head]=byte;head=next;
}
static uint32_t now(void){uint32_t t;ATOMIC_BLOCK(ATOMIC_RESTORESTATE){t=milliseconds;}return t;}
int main(void){
    /* USART1 board header D18/TX1 and D19/RX1; USART0 is USB diagnostics. */
    UBRR1H=0;UBRR1L=3;UCSR1A=0;UCSR1B=_BV(RXEN1)|_BV(TXEN1)|_BV(RXCIE1);UCSR1C=_BV(UCSZ11)|_BV(UCSZ10);
    UBRR0H=0;UBRR0L=16;UCSR0A=_BV(U2X0);UCSR0B=_BV(TXEN0)|_BV(RXEN0);UCSR0C=_BV(UCSZ01)|_BV(UCSZ00);
    TCCR0A=_BV(WGM01);TCCR0B=_BV(CS01)|_BV(CS00);OCR0A=249;TIMSK0=_BV(OCIE0A);
    DDRB|=_BV(DDB7); /* A000067 built-in LED is PB7 (D13). */
    struct oma_receiver receiver;oma_receiver_reset(&receiver);
    uint8_t tx[OMA_FRAME],tx_index=0;uint32_t sequence=0,last_rx=0,last_report=0;
    bool running=true;char diagnostic[256]={0};uint8_t diagnostic_index=0;
    oma_frame(sequence,tx);sei();
    for(;;){
        uint32_t t=now();
        if(t>=500 && running && (UCSR1A&_BV(UDRE1))){UDR1=tx[tx_index++];if(tx_index==OMA_FRAME){tx_index=0;oma_frame(++sequence,tx);}}
        while(tail!=head){uint8_t b=ring[tail];tail++;if(oma_receive(&receiver,b))last_rx=t;}
        if(UCSR0A&_BV(RXC0)){
            uint8_t command=UDR0;
            if(command=='p')running=false;
            if(command=='s')running=true;
            if(command=='r'){oma_receiver_reset(&receiver);ATOMIC_BLOCK(ATOMIC_RESTORESTATE){uart_errors=0;ring_overruns=0;}last_rx=0;}
        }
        if(diagnostic[diagnostic_index] && (UCSR0A&_BV(UDRE0)))UDR0=(uint8_t)diagnostic[diagnostic_index++];
        if(t-last_report>=1000 && !diagnostic[diagnostic_index]){
            uint32_t errors,overruns;ATOMIC_BLOCK(ATOMIC_RESTORESTATE){errors=uart_errors;overruns=ring_overruns;}
            /* Print high/low 32-bit halves to avoid unsupported AVR printf uint64 formats. */
            snprintf(diagnostic,sizeof(diagnostic),"ms=%lu frames=%lu good=%lu bits=%lu:%lu errors=%lu:%lu gaps=%lu reorder=%lu crc=%lu hdr=%lu uart=%lu overrun=%lu up=%u\n",
                (unsigned long)t,(unsigned long)receiver.count.frames,(unsigned long)receiver.count.good_frames,
                (unsigned long)(receiver.count.evaluated_bits>>32),(unsigned long)receiver.count.evaluated_bits,
                (unsigned long)(receiver.count.bit_errors>>32),(unsigned long)receiver.count.bit_errors,
                (unsigned long)receiver.count.sequence_gaps,(unsigned long)receiver.count.reordered,(unsigned long)receiver.count.bad_crc,
                (unsigned long)receiver.count.bad_headers,(unsigned long)errors,(unsigned long)overruns,
                (last_rx!=0 && t-last_rx<100)?1:0);
            diagnostic_index=0;last_report=t;
        }
        if(last_rx!=0 && t-last_rx<100)PORTB|=_BV(PORTB7);else PORTB&=(uint8_t)~_BV(PORTB7);
    }
}
