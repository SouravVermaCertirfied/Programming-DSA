#ifndef _LWIPOPTS_H
#define _LWIPOPTS_H

// Common settings for poll-based / background lwIP mode (no operating system)
#define NO_SYS 1
#define LWIP_SOCKET 0
#define LWIP_NETCONN 0

// Core networking protocols enabled for AP mode, DHCP server & web server
#define LWIP_ARP 1
#define LWIP_ETHERNET 1
#define LWIP_ICMP 1
#define LWIP_RAW 1
#define LWIP_TCP 1
#define LWIP_UDP 1
#define LWIP_DHCP 1
#define LWIP_DHCPS 1      // <-- CRITICAL: Enables the built-in DHCP server for AP mode
#define LWIP_AUTOIP 0
#define LWIP_SNMP 0
#define LWIP_IGMP 0
#define LWIP_DNS 0
#define LWIP_MDNS 0

// Memory and buffer allocations
#define MEM_ALIGNMENT 4
#define MEM_SIZE 4000
#define MEMP_NUM_PBUF 15
#define MEMP_NUM_TCP_PCB 10
#define PBUF_POOL_SIZE 24

// TCP Settings & Sanity Check Resolution
#define TCP_MSS 1460
#define TCP_SND_BUF (8 * TCP_MSS)
#define TCP_WND (4 * TCP_MSS)
#define TCP_SND_QUEUELEN ((4 * (TCP_SND_BUF) + (TCP_MSS - 1)) / (TCP_MSS))

// Fixes the lwip_sanity_check error by matching segments to send queue length
#define MEMP_NUM_TCP_SEG TCP_SND_QUEUELEN

#endif