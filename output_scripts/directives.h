/*
 * directives.h
 * Auto-generated C/C++ HLS Pragma Header by HDLP ML Recommender
 * Kernel: aes | Top Module: aes_shiftRows
 */

#ifndef HDLP_DIRECTIVES_H
#define HDLP_DIRECTIVES_H

#pragma HLS pipeline II=1
#pragma HLS unroll factor=1
#pragma HLS array_partition type=cyclic factor=8 dim=1

#endif // HDLP_DIRECTIVES_H
