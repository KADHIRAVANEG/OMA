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
    uint8_t tx[OMA_FRAME];uint32_t sequence=0,last_rx=0,last_report=0;
    struct oma_tx_gate txgate={0};
    uint32_t rx_epoch=0,reset_refused=0,diagnostic_faults=0,report_attempt=0;
    char diagnostic[OMA_DIAGNOSTIC_CAPACITY]={0};uint16_t diagnostic_index=0;
    oma_frame(sequence,tx);sei();
    for(;;){
        uint32_t t=now();
        if(UCSR1A&_BV(TXC1))oma_tx_note_complete(&txgate);
        if(t>=500 && oma_tx_can_queue(&txgate) && (UCSR1A&_BV(UDRE1))){
            /* A freshly queued UART character cannot complete in these few
             * cycles. Clear the write-one-to-clear TXC after loading UDR.
             * U2X1 and MPCM1 intentionally remain zero in this mode. */
            ATOMIC_BLOCK(ATOMIC_RESTORESTATE){UDR1=tx[txgate.offset];UCSR1A=_BV(TXC1);}
            if(oma_tx_note_queued(&txgate))oma_frame(++sequence,tx);
        }
        while(tail!=head){uint8_t b=ring[tail];tail++;if(oma_receive(&receiver,b))last_rx=t;}
        /* FE/DOR/UPE describe the next readable byte; sample status
         * before UDR0 advances the buffered receiver. A console error
         * must neither act as a command nor silently qualify the run. */
        uint8_t console_status=UCSR0A;
        if(console_status&_BV(RXC0)){
            uint8_t command=UDR0;
            bool console_error=(console_status&(_BV(FE0)|_BV(DOR0)|_BV(UPE0)))!=0;
            if(oma_console_command(&txgate,command,console_error,&diagnostic_faults)){
                bool accepted=false;
                /* This is only a local gate; the operator must pause the
                 * peer and establish receiver drain before requesting reset. */
                ATOMIC_BLOCK(ATOMIC_RESTORESTATE){
                    if(oma_rx_reset_allowed(&txgate,tail==head,(UCSR1A&_BV(RXC1))!=0)){
                        uart_errors=0;ring_overruns=0;accepted=true;
                    }
                }
                if(accepted){oma_receiver_reset(&receiver);rx_epoch++;last_rx=0;}
                else reset_refused++;
            }
        }
        if(diagnostic[diagnostic_index] && (UCSR0A&_BV(UDRE0)))UDR0=(uint8_t)diagnostic[diagnostic_index++];
        if(t-last_report>=1000 && !diagnostic[diagnostic_index]){
            uint32_t errors,overruns;uint8_t queued;bool rx_pending;
            ATOMIC_BLOCK(ATOMIC_RESTORESTATE){errors=uart_errors;overruns=ring_overruns;queued=(uint8_t)(head-tail);rx_pending=(UCSR1A&_BV(RXC1))!=0;}
            /* Print high/low 32-bit halves to avoid unsupported AVR printf uint64 formats. */
            int n=snprintf(diagnostic,sizeof(diagnostic),"ms=%lu frames=%lu good=%lu bits=%lu:%lu errors=%lu:%lu gaps=%lu reorder=%lu crc=%lu hdr=%lu uart=%lu overrun=%lu up=%u epoch=%lu paused=%u txseq=%lu rxq=%u rxpending=%u resetrefused=%lu diagfault=%lu report=%lu",
                (unsigned long)t,(unsigned long)receiver.count.frames,(unsigned long)receiver.count.good_frames,
                (unsigned long)(receiver.count.evaluated_bits>>32),(unsigned long)receiver.count.evaluated_bits,
                (unsigned long)(receiver.count.bit_errors>>32),(unsigned long)receiver.count.bit_errors,
                (unsigned long)receiver.count.sequence_gaps,(unsigned long)receiver.count.reordered,(unsigned long)receiver.count.bad_crc,
                (unsigned long)receiver.count.bad_headers,(unsigned long)errors,(unsigned long)overruns,
                (last_rx!=0 && t-last_rx<100)?1u:0u,
                (unsigned long)rx_epoch,oma_tx_is_paused(&txgate)?1u:0u,(unsigned long)sequence,
                (unsigned)queued,rx_pending?1u:0u,(unsigned long)reset_refused,(unsigned long)diagnostic_faults,(unsigned long)++report_attempt);
            if(n<0 || !oma_console_seal(diagnostic,sizeof(diagnostic),(size_t)n)){diagnostic[0]='\0';diagnostic_faults++;}
            diagnostic_index=0;last_report=t;
        }
        if(last_rx!=0 && t-last_rx<100)PORTB|=_BV(PORTB7);else PORTB&=(uint8_t)~_BV(PORTB7);
    }
}
